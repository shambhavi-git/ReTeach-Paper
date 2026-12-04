"""The command line: a paper in, a walkthrough out.

    reteach check <path>        sanity checks only; no model, no network
    reteach plan  <path|id>     the prepared plan; no model
    reteach <doi|pmcid|path>    fetch, prepare, and teach when a model is set up

Three rules shape this module.

**Offline first.** ``check`` and ``plan`` run with no network and no model.
A local JATS file works today with nothing configured. The modules that need a
model (llm, analysis, teach) are imported lazily inside the commands that use
them, so a half-built teach.py cannot stop someone planning a paper.

**Say what is missing.** The product rule is paper first, never assume. So the
CLI prints what it could not get -- no Results prose, no usable Methods, no
PDF so no readable panel letters, figures that may not be shown -- rather than
quietly producing a confident-looking walkthrough built on less than it claims.

**Blockers stop the run.** ``prepare`` returns blockers when a walkthrough
would mislead rather than merely omit. Teaching does not proceed past one
unless the reader asks for it explicitly with ``--force``.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

from .model import RightsTier, SectionKind
from .pipeline import WalkthroughPlan, prepare

#: Exit codes. 0 ok, 1 something is wrong with the paper, 2 we could not get it.
EXIT_OK = 0
EXIT_BLOCKED = 1
EXIT_NO_PAPER = 2


# --- loading ------------------------------------------------------------------


def _is_identifier(value: str) -> bool:
    """True when this looks like something to fetch rather than a file to open."""
    return not Path(value).exists()


def _load_plan(
    target: str,
    *,
    segment_figures: bool = False,
    cache_dir: Optional[Path] = None,
    allow_network: bool = True,
    out: Optional[object] = None,
) -> tuple[Optional[WalkthroughPlan], list[str]]:
    """Get a paper and prepare it. Returns (plan, messages).

    A local path is read directly, with no network touched at all. Anything
    else goes through fetch.py and its source order; if that is forbidden
    (``--offline``) or fails, we return no plan and say which doors were tried.
    """
    messages: list[str] = []
    path = Path(target)

    if path.exists() and path.is_file():
        data = path.read_bytes()
        if data[:1024].lstrip().startswith(b"%PDF-"):
            messages.append(
                f"{path}: a PDF, not structured full text. Rights tier C: we "
                "can analyse it, and figures are rendered from your copy and "
                "never stored. PDF ingest is not built yet, so there is "
                "nothing to plan from this file."
            )
            return None, messages
        xml = path.read_text(encoding="utf-8", errors="replace")
        from .jats import read_jats

        paper = read_jats(xml, path.stem)
        plan = prepare(
            paper, xml=xml, segment_figures=segment_figures, image_dir=cache_dir
        )
        return plan, messages

    if not allow_network:
        messages.append(
            f"{target!r} is not a local file, and --offline forbids fetching it."
        )
        return None, messages

    from .fetch import FetchError, PaperFetcher

    try:
        result = PaperFetcher(cache_dir=cache_dir).fetch(target)
    except FetchError as exc:
        messages.append(str(exc))
        return None, messages

    messages.append(result.summary())
    if not result.paper:
        return None, messages

    plan = prepare(
        result.paper,
        xml=result.xml,
        segment_figures=segment_figures,
        image_dir=cache_dir,
    )
    if result.pdf_path:
        plan.warnings.append(f"PDF held at {result.pdf_path}; render figures from it")
    for note in result.notes:
        plan.warnings.append(note)
    return plan, messages


# --- reporting ----------------------------------------------------------------


def _print_coverage(plan: WalkthroughPlan, stream) -> None:
    """What the reader is entitled to know about completeness."""
    coverage = plan.coverage()
    print("\ncoverage", file=stream)
    print(
        f"  figures: {coverage['main_figures']} main,"
        f" {coverage['supplementary_figures']} supplementary",
        file=stream,
    )
    print(
        f"  panels : {coverage['panels']}"
        f" ({coverage['panels_located_in_image']} located in the image,"
        f" {coverage['figures_taught_whole']} figures taught whole)",
        file=stream,
    )
    if coverage["supplementary_items_named_not_read"]:
        print(
            f"  supplementary items named but not read:"
            f" {coverage['supplementary_items_named_not_read']}",
            file=stream,
        )
    for gap in coverage["gaps"]:
        print(f"  gap    : {gap['kind']}: {gap['detail']}", file=stream)


def _print_plan(plan: WalkthroughPlan, stream, *, coverage: bool = True) -> None:
    print(plan.summary(), file=stream)
    if coverage:
        _print_coverage(plan, stream)


# --- commands -----------------------------------------------------------------


def cmd_check(args: argparse.Namespace, stream) -> int:
    """Sanity checks only. No model, no network for a local file."""
    plan, messages = _load_plan(
        args.target, allow_network=not args.offline, out=stream
    )
    for message in messages:
        print(message, file=stream)
    if plan is None:
        return EXIT_NO_PAPER

    assert plan.sanity is not None
    print(plan.sanity.summary(), file=stream)

    usable = ", ".join(s.value for s in plan.citable_sources) or "none"
    print(f"\nsources we hold enough of to cite: {usable}", file=stream)
    for kind in (SectionKind.RESULTS, SectionKind.METHODS):
        if kind not in plan.citable_sources:
            held = len(plan.paper.section_text(kind))
            print(
                f"  {kind.value}: only {held:,} characters held, too little to "
                "claim as a source",
                file=stream,
            )

    print(
        f"\nlicence: {plan.paper.licence or 'none stated'}"
        f" (tier {plan.paper.rights_tier.value},"
        f" {'figures may be shown' if plan.paper.rights_tier.may_display_figures else 'analysis only'})",
        file=stream,
    )
    return EXIT_OK if plan.can_proceed and plan.sanity.ok else EXIT_BLOCKED


def cmd_plan(args: argparse.Namespace, stream) -> int:
    """The prepared plan, printed. Never calls a model."""
    plan, messages = _load_plan(
        args.target,
        segment_figures=args.segment_figures,
        cache_dir=Path(args.cache_dir) if args.cache_dir else None,
        allow_network=not args.offline,
        out=stream,
    )
    for message in messages:
        print(message, file=stream)
    if plan is None:
        return EXIT_NO_PAPER

    _print_plan(plan, stream)

    if args.panels:
        print("\npanel tasks", file=stream)
        for figure_task in plan.figures:
            label = figure_task.figure.label or "(unlabelled figure)"
            if figure_task.whole_figure:
                note = "; ".join(figure_task.notes) or "no panels identified"
                print(f"  {label}: taught whole ({note})", file=stream)
            for panel in figure_task.panels:
                ready = "ready" if panel.ready else "NOT ENOUGH CONTEXT"
                print(
                    f"  {label} {panel.panel_label}: {ready},"
                    f" {len(panel.body_sentences)} citing sentence(s),"
                    f" {'methods attached' if panel.methods_excerpt else 'no methods'},"
                    f" {'located' if panel.located else 'not located in image'}",
                    file=stream,
                )

    return EXIT_OK if plan.can_proceed else EXIT_BLOCKED


def cmd_teach(args: argparse.Namespace, stream) -> int:
    """Fetch, prepare, and run the model passes to produce a walkthrough.

    Everything up to the model runs regardless. The model passes are attempted
    only when a client can be built, and their absence is reported plainly
    rather than failing the whole run: a plan is a useful thing on its own.
    """
    cache_dir = Path(args.cache_dir) if args.cache_dir else None
    plan, messages = _load_plan(
        args.target,
        segment_figures=args.segment_figures,
        cache_dir=cache_dir,
        allow_network=not args.offline,
        out=stream,
    )
    for message in messages:
        print(message, file=stream)
    if plan is None:
        return EXIT_NO_PAPER

    _print_plan(plan, stream)

    if plan.blockers and not args.force:
        print(
            "\nnot teaching this paper: the blockers above mean a walkthrough "
            "would mislead rather than merely omit. Re-run with --force if you "
            "want it anyway.",
            file=stream,
        )
        return EXIT_BLOCKED

    client, why = _build_client(args)
    if client is None:
        print(f"\nno model client: {why}", file=stream)
        print(
            "The plan above is complete and was produced without a model. "
            "Set ANTHROPIC_API_KEY and install the anthropic package to teach.",
            file=stream,
        )
        return EXIT_OK

    document = _teach(plan, client, stream, reader_profile=args.profile)
    if document is None:
        return EXIT_OK

    out_path = Path(args.output) if args.output else Path(f"{plan.paper.id}-walkthrough.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(document, encoding="utf-8")
    print(f"\nwalkthrough written to {out_path}", file=stream)
    return EXIT_OK


# --- model wiring (lazy, optional) --------------------------------------------


def _build_client(args: argparse.Namespace):
    """Build a model client, or explain why we cannot. Never raises.

    llm.py is built by another part of the project and may be incomplete, so
    every failure here is reported and the run continues without a model.
    """
    if getattr(args, "no_model", False):
        return None, "--no-model was given"
    try:
        from . import llm
    except Exception as exc:  # noqa: BLE001 - a half-built module must not crash the CLI
        return None, f"llm module unavailable ({type(exc).__name__}: {exc})"
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None, "ANTHROPIC_API_KEY is not set"
    try:
        return llm.build_client(cache_dir=args.cache_dir or ".reteach-cache/llm"), ""
    except Exception as exc:  # noqa: BLE001
        return None, f"{type(exc).__name__}: {exc}"


def _teach(plan: WalkthroughPlan, client, stream, *, reader_profile: str = "phd"):
    """Run the analysis and teaching passes, if those modules are ready.

    teach.py is being built in parallel. When it is not importable we still run
    the analysis pass and write what it produced, because an argument map and
    panel readings are worth having without the prose around them.
    """
    try:
        from . import analysis
    except Exception as exc:  # noqa: BLE001
        print(f"\nanalysis module unavailable ({exc}); stopping after the plan.", file=stream)
        return None

    print("\nreading the paper's argument...", file=stream)
    try:
        argument = analysis.map_argument(plan, client)
    except Exception as exc:  # noqa: BLE001
        print(f"  argument map failed: {type(exc).__name__}: {exc}", file=stream)
        return None
    print(argument.summary(), file=stream)

    readings = []
    tasks = [p for figure in plan.figures for p in figure.panels]
    use_image = plan.paper.rights_tier is RightsTier.A_OPEN
    for index, task in enumerate(tasks, start=1):
        print(
            f"  panel {index}/{len(tasks)}: {task.figure_label or '?'} {task.panel_label}",
            file=stream,
        )
        try:
            readings.append(analysis.read_panel(task, client, use_image=use_image))
        except Exception as exc:  # noqa: BLE001
            print(f"    failed: {type(exc).__name__}: {exc}", file=stream)

    try:
        from . import teach
    except Exception as exc:  # noqa: BLE001
        print(
            f"\nteach module not available yet ({type(exc).__name__}: {exc}); "
            "writing the analysis instead of a taught walkthrough.",
            file=stream,
        )
        return _fallback_document(plan, argument, readings)

    print(f"\nteaching, profile: {reader_profile}...", file=stream)
    try:
        # The analysis is paid for once and rendered per reader, so the
        # teaching view is built first and the profile only chooses wording.
        paper = plan.paper
        view = teach.from_analysis(
            argument,
            readings,
            paper_id=paper.id,
            title=paper.title,
            may_display_figures=paper.rights_tier.may_display_figures,
            coverage=plan.coverage(),
            gaps=paper.gaps,
            supplements=paper.supplementary,
            warnings=plan.warnings,
        )
        walkthrough = teach.write_walkthrough(
            plan, view, client, teach.ReaderProfile(level=reader_profile)
        )
        for problem in getattr(walkthrough, "problems", []):
            print(f"  problem: {problem}", file=stream)
        return teach.render_walkthrough(walkthrough)
    except Exception as exc:  # noqa: BLE001
        print(f"\nteaching failed ({type(exc).__name__}: {exc}); "
              "writing the analysis instead.", file=stream)
        return _fallback_document(plan, argument, readings)


def _fallback_document(plan: WalkthroughPlan, argument, readings) -> str:
    """A plain markdown record of what we understood, when teaching is not ready.

    This is not the product's walkthrough and does not pretend to be: it is the
    checked analysis, written down, so a run is never wasted.
    """
    lines = [
        f"# {plan.paper.title or plan.paper.id}",
        "",
        "> This is the **analysis record**, not the taught walkthrough: the",
        "> teaching pass was not available when this was produced.",
        "",
        "## What we hold",
        "",
        "```",
        plan.summary(),
        "```",
        "",
        "## The paper's argument",
        "",
        "```",
        argument.summary(),
        "```",
        "",
        "## Panel readings",
        "",
    ]
    for reading in readings:
        lines.append(f"### {reading.figure_label or '?'} {reading.panel_label}")
        lines.append("")
        lines.append("```")
        lines.append(reading.summary())
        lines.append("```")
        lines.append("")
    return "\n".join(lines)


# --- argument parsing ---------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reteach",
        description=(
            "Read a scientific paper like a senior researcher, then teach the "
            "whole paper, figures included."
        ),
    )
    parser.add_argument(
        "--version", action="store_true", help="print the version and exit"
    )
    sub = parser.add_subparsers(dest="command")

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "target",
            help="a DOI, a PMCID, a URL, or a path to a JATS XML or PDF file",
        )
        p.add_argument(
            "--offline",
            action="store_true",
            help="never touch the network; local files only",
        )
        p.add_argument(
            "--cache-dir",
            default=None,
            help="where to keep fetched PDFs, rendered figures and model answers",
        )

    check = sub.add_parser(
        "check", help="run the sanity checks only; no model, no fetching"
    )
    common(check)
    check.set_defaults(handler=cmd_check, segment_figures=False)

    plan_cmd = sub.add_parser("plan", help="print the walkthrough plan; never calls a model")
    common(plan_cmd)
    plan_cmd.add_argument(
        "--panels", action="store_true", help="list every panel task"
    )
    plan_cmd.add_argument(
        "--segment-figures",
        action="store_true",
        help="locate panels in the figure images (needs the images)",
    )
    plan_cmd.set_defaults(handler=cmd_plan)

    teach_cmd = sub.add_parser("teach", help="fetch, prepare and teach the paper")
    common(teach_cmd)
    teach_cmd.add_argument("-o", "--output", default=None, help="where to write the markdown")
    teach_cmd.add_argument(
        "--profile",
        default="phd",
        choices=("undergraduate", "phd", "expert"),
        help="who is being taught; changes wording and depth, never the claims",
    )
    teach_cmd.add_argument("--no-model", action="store_true", help="stop after the plan")
    teach_cmd.add_argument("--force", action="store_true", help="teach despite blockers")
    teach_cmd.add_argument("--segment-figures", action="store_true")
    teach_cmd.set_defaults(handler=cmd_teach)

    return parser


#: The subcommand names, so a bare target is not mistaken for one.
COMMANDS = ("check", "plan", "teach")


def _normalise(argv: Sequence[str]) -> list[str]:
    """Let ``reteach <doi-or-path>`` mean ``reteach teach <doi-or-path>``.

    The common case is one paper and no ceremony, so the verb is optional.
    A leading flag (``--version``, ``-h``) is left alone.
    """
    args = list(argv)
    for index, item in enumerate(args):
        if item.startswith("-"):
            continue
        if item not in COMMANDS:
            return args[:index] + ["teach"] + args[index:]
        return args
    return args


def main(argv: Optional[Sequence[str]] = None, stream=None) -> int:
    stream = stream or sys.stdout
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

    if not argv:
        parser.print_help(stream)
        return EXIT_OK
    if argv[0] in ("--version", "-V"):
        from . import __version__

        print(f"reteach {__version__}", file=stream)
        return EXIT_OK

    args = parser.parse_args(_normalise(argv))
    if not getattr(args, "handler", None):
        parser.print_help(stream)
        return EXIT_OK
    return args.handler(args, stream)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
