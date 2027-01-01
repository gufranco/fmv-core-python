# Contributing

## Report a problem

Open an [issue](https://github.com/gufranco/fmv-core-python/issues) with the version, the
exact command, and what you saw. Report a
security problem through [SECURITY.md](SECURITY.md).

## Set up

You need [uv](https://docs.astral.sh/uv/), `ffmpeg` with `ffprobe`, and a C
compiler as `cc`.

```bash
git clone https://github.com/gufranco/fmv-core-python.git
cd fmv-core-python
make hooks
```

## Send a change

1. Read [AGENTS.md](AGENTS.md), the rules every change follows, and
   [FAMILY.md](FAMILY.md), the standard all members of the family share.
2. Check both players against a change to the core. Each has a golden test and a
   regression set that show whether its picture or sound moved.
3. Add a test that fails without your change. Coverage stays at 100%.
4. Run the gates in [AGENTS.md](AGENTS.md). The commit hook runs them too.
5. Write the commit subject as a
   [Conventional Commit](https://www.conventionalcommits.org/), such as
   `fix(sound): keep the last sample`. Releases are made from these subjects.

Never add a film, a ROM or a BIOS to the repository.
