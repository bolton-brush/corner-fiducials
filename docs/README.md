# Detector documentation

This directory explains how `corner-fiducials` finds possible reference marks in a grayscale
radiograph, what its output means, and what has been checked. The repository
[README](../README.md) covers installation and a first call; the
[review example](../examples/review/README.md) explains how to inspect images interactively.

## The problem and the output

A film can have four reference marks made by a known punching device. Their documented
positions in millimetres provide a shape to search for in the scanned image. The task is
to find observed marks and determine which reference pattern and A/B/C/D assignment could
explain them. Images can contain faint marks, several punchings, or unrelated spots that
look similar. Some collections used identical patterns.

The detector therefore returns proposals rather than one accepted answer. A **candidate**
is a possible mark location. A **hypothesis** assigns four candidates to a template's
A/B/C/D labels. A **group** combines explanations of the same four candidates. Scores help
rank them; warnings describe ambiguity, weak evidence, shared spots and search limits.

## The five stages

1. **Find candidates** across the image using bright/dark spot filters at several sizes.
2. **Search locally** near positions suggested by three existing candidates. The current
   procedure seeds B/C and searches A/D; it does not recover every missing-candidate case.
3. **Fit reference patterns** to four observed candidates using rotation, translation,
   reflection and uniform scale. Compare predicted and observed positions.
4. **Group explanations** of the same four spots, retaining close template/name alternatives
   and recording conflicts between groups that share spots.
5. **Suggest review order** using scores and shared-spot conflicts. Keep all retained groups,
   including those not preferred, for human inspection.

[algorithm.md](algorithm.md) walks through each stage and explains its decisions and limits.

## Reading guide

| Document | Reader and purpose |
|---|---|
| [algorithm.md](algorithm.md) | Understand the sequential method, geometric model, scoring and bounded search. |
| [api.md](api.md) | Integrate the library: inputs, outputs, public records, settings and warnings. |
| [templates.md](templates.md) | Check the reference source, A/B/C/D conventions, unique patterns and collection aliases. |
| [uncertainty.md](uncertainty.md) | Interpret ambiguous names, competing groups, weak matches and incomplete search. |
| [validation.md](validation.md) | Assess existing evidence and plan an independent real-image evaluation. Maintainers update it when evidence changes. |
| [development.md](development.md) | Set up an environment, run tests, build artifacts and maintain the public contract. |
