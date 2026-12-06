# OpenBike development workflow

Use a separate Git worktree for every new OpenBike task that changes repository files. Create a task branch from the intended base and work in a sibling directory, for example `git worktree add -b feat/<task> ../openbike-<task> main`.

Use the primary checkout to integrate reviewed changes. Keep local world data and tools accessible from each worktree using the existing local setup.
