# Contributor documentation

These documents explain everything that was done in HSM STUDIO v1.0, in what order, how
it was done and why, so that someone who has never seen the project (a developer or an
AI agent) can understand it, rebuild it and extend it. The documents for *users* are in
the root of the repository: [README](../README.md), [CHANGES](../CHANGES.md),
[HISTORY](../HISTORY.md), [TECHNICAL](../TECHNICAL.md). Start with
[AGENTS.md](../AGENTS.md) for the rules and [CONTRIBUTING.md](../CONTRIBUTING.md) for how
to help.

| # | Document | Read it to… |
|---|---|---|
| 1 | [Architecture](01-architecture.md) | see how the patch set, the hooks and our code fit into Hotone's firmware |
| 2 | [Build system](02-build-system.md) | know the update-file format, the memory plan and what `build.py`, `assemble.py` and `make_patcher.py` do, step by step. Includes the recipe for adding a patch |
| 3 | [Reverse-engineering notes](03-reverse-engineering-notes.md) | find the stock routines, state variables, storage areas and conventions we rely on, and learn how they were found |
| 4 | [Features and design](04-features-and-design.md) | learn how each feature works, where its code is, where it stores data and why it was designed so |
| 5 | [Testing and the emulator](05-testing-and-emulator.md) | verify a change with the emulator in `tools/emulator/`; understand the method; know what has been confirmed on hardware |
| 6 | [Release process](06-release-process.md) | cut a release without publishing anything that must not be published |
| 7 | [Lessons and pitfalls](07-lessons-and-pitfalls.md) | avoid the mistakes that were already made |
| 8 | [Timeline](08-timeline.md) | follow the project from the first question to v1.0, step by step |
| 9 | [Roadmap and open questions](09-roadmap-and-open-questions.md) | pick up unfinished work or ideas |

## Conventions used in these documents

* **Addresses** are always for Hotone's official Ampero Mini **V2.2** file (SHA-256
  `2928e3ca…6f7c`). `0x0000xxxx` is the program (ROM) area, `0x2000xxxx` is RAM,
  `0x80xxxxxx` is the SDRAM image loaded at boot. They mean nothing for any other file.
* **"Stock"** means Hotone's V2.2 behaviour or code. **"Hook"** means a place in the stock
  program where `build.py` plants a branch into our code.
* **"Preset"** is a user preset (99 user slots plus 99 factory ones). **"Scene"** is a
  variation inside a preset (BASE plus up to three more).
* **Emulator renders**: pictures in `images/` come from the firmware's own drawing code
  running in an emulator, with a demonstration preset. They are not photographs of a pedal.
* Hotone's own source, which the company published for this pedal, is the best map of
  the stock program. This repository does not copy it; read it at
  [hotonelabs/AmperoMini](https://github.com/hotonelabs/AmperoMini).
