import argparse
import pathlib
import subprocess
import shlex
import sys
import contextlib
from collections.abc import Generator
import textwrap

def run(*cmd: str) -> str:
    print(f"+ {shlex.join(cmd)}", flush=True, file=sys.stderr)
    subprocess.check_output(cmd, text=True)


@contextlib.contextmanager
def cd(d: pathlib.Path) -> Generator[None]:
    print(f"pushd {d}", flush=True, file=sys.stderr)
    with contextlib.chdir(d):
        yield
    print(f"popd # {d}", flush=True, file=sys.stderr)

def getArgs() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rewrite a committer and author while leaving commit date intact")
    parser.add_argument("repo", type=pathlib.Path, help="The path to the repo being edited.")
    parser.add_argument("-o", "--output", type=pathlib.Path, help="The path to write the new repo to. By default this is <repo>-updated")
    parser.add_argument("-n", "--old-name", help="The author/committer's name to rewrite. Default is all authors")
    parser.add_argument("-e", "--old-email", help="The author/committer's old email.")
    parser.add_argument("-N", "--new-name", required=True, help="The new name for the author/committer")
    parser.add_argument("-E", "--new-email", required=True, help="The author/committer's new email")

    args = parser.parse_args()
    args.repo: pathlib.Path = args.repo.resolve()

    if not args.repo.exists():
        raise OSError(f"'{args.repo}' does not exist. Did you spell it right?")

    if not (args.repo / ".git").exists():
        raise OSError(f"'{args.repo}' is not a git repository.")

    if len(args.repo.parents) < 1:
        raise OSError(f"'{args.repo}' looks suspicously like root... Aborting.")

    if args.output is None:
        args.output: pathlib.Path = args.repo.parent / f"{args.repo.name}-updated"

    args.output = args.output.resolve()
    if args.repo == args.output:
        raise ValueError(f"This tool does not support in-place DESTRUCTIVE changes. Aborting..")

    if len(args.output.parents) < 1 or not args.output:
        raise OSError(f"'{args.output}' looks suspicously like root... Aborting.")

    return args


def rewrite_author(args: argparse.Namespace) -> None:
    if args.old_name is not None:
        name_filter=f"""
            if commit.author_name == b"{args.old_name}":
                commit.author_name = b"{args.new_name}"
            if commit.committer_name == b"{args.old_name}":
                commit.committer_name = b"{args.new_name}"
        """
    else:
        name_filter=f"""
            commit.author_name = b"{args.new_name}"
            commit.committer_name = b"{args.new_name}"
        """

    if args.old_email is not None:
        email_filter=f"""
            if commit.author_email == b"{args.old_email}":
                commit.author_email = b"{args.new_email}"
            if commit.committer_email == b"{args.old_email}":
                commit.committer_email = b"{args.new_email}"
        """
    else:
        email_filter=f"""
            commit.author_email = b"{args.new_email}"
            commit.committer_email = b"{args.new_email}"
        """

    preserve_dates = """
        # preserve original dates
        commit.author_date = commit.author_date
        commit.committer_date = commit.committer_date
    """
    full_callback = textwrap.dedent(name_filter) + textwrap.dedent(email_filter) + textwrap.dedent(preserve_dates)
    # full_callback = full_callback.strip()
    run("git", "filter-repo", '--force', "--commit-callback", full_callback)

def main(args: argparse.Namespace):
    args.repo: pathlib.Path = args.repo
    args.output: pathlib.Path = args.output
    run("rm", "-rf", str(args.output))
    run("cp", "-r", str(args.repo), str(args.output))

    with cd(args.output):
        rewrite_author(args)




if __name__ == "__main__":
    args = getArgs()
    main(args)
