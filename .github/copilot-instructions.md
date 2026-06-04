# GitHub Copilot Instructions — CLI Tester and Generator

<!-- This file was generated once by copier (Lobaro Python template) and is yours to extend.
     VS Code also picks up .github/instructions/lobaro-template.instructions.md automatically,
     which defines project conventions (layout, patterns, workflow, CLI).
     JetBrains only reads this file — sync from lobaro-template.instructions.md after `copier update`. -->

- Branches should follow conventional-branches.
- Commits should follow conventional-commits.
- Commit first line should be at most 50 characters, and the whole message
  should be at most 72 characters per line.
- All code and MD files should try to only use 80 characters per line, but this is not a hard requirement.
- Testing should first be done with `tox -e lint` then `tox` for testing.
