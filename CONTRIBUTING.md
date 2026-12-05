Contributing to KobraPy
=======================

Contributions to KobraPy are welcome! Whether you want to fix a bug, suggest a
feature, or improve the documentation, your help is appreciated.

Getting Started
---------------

Before contributing, please read the [README](README.md) and the
[user manual](docs/manual.md) to familiarize yourself with the project.

If you are using KobraPy for a programming exercise, follow the
[exercise instructions](docs/exercise.md) instead. The exercise involves
creating your own project, rather than contributing directly to KobraPy.

Contribution Workflow
---------------------

1. Open an issue describing the problem or proposed improvement, or choose
   an existing issue.
2. Fork the repository and create a branch from `dev`, named as described in
   [`docs/conventions.md`](docs/conventions.md) (e.g.
   `feat/<issue-number>/<short-description>`).
3. Make your changes, following the conventions below.
4. Submit a pull request **targeting the `dev` branch** and referencing the
   corresponding issue (e.g. `Closes #12`).
5. Participate in the review and discussion of your contribution.

Please keep contributions focused and reasonably small to facilitate review.

Branches
--------

- `main` holds the stable code and only receives changes from `dev`.
- `dev` is where development happens. All feature and bug-fix pull requests
  should target it.

If your pull request was opened against `main`, you can change its base to
`dev` with the **Edit** button next to the pull request title.

Project Structure
-----------------

The code is planned to move from the single `kobra.py` file into smaller
modules. See [`docs/architecture.md`](docs/architecture.md) for the current
and planned structure, and check it before starting changes to `kobra.py`.

Conventions
-----------

- Write code, comments, and documentation in English.
- Follow [PEP 8](https://peps.python.org/pep-0008/) coding conventions.
- Keep documentation consistent with your changes.
- Preserve existing copyright notices and follow the project's GPL licensing
  terms.

Code of Conduct
---------------

All contributors are expected to follow our
[Code of Conduct](CODE_OF_CONDUCT.md).

Thank you for helping improve KobraPy!
