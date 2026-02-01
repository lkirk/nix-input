from collections.abc import Iterator
from datetime import datetime
from typing import Literal, Self, TypedDict, cast

from pydantic import BaseModel, TypeAdapter, ValidationError
from requests import get

from ..config import Channel
from ..revision import Commit

GH_BASE = "https://github.com"
GH_API_BASE = "https://api.github.com"
GH_API_HDRS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


# NB: readable url, not api url
def github_tarball_url(proj: str, sha: str) -> str:
    return f"{GH_BASE}/{proj}/archive/{sha}.tar.gz"


# NB: readable url, not api url
def github_compare_url(proj: str, ref1: str, ref2: str) -> str:
    return f"{GH_BASE}/{proj}/compare/{ref1}...{ref2}"


class GitCommitAuthor(BaseModel):
    name: str
    email: str
    date: datetime


class GitCommit(BaseModel):
    author: GitCommitAuthor
    committer: GitCommitAuthor
    message: str


class GithubCommit(BaseModel):
    commit: GitCommit
    sha: str

    def to_commit(self: Self) -> Commit:
        commit = self.commit
        author = commit.author
        committer = commit.committer
        return Commit(
            sha=self.sha,
            author=f"{author.name} <{author.email}>",
            committer=f"{committer.name} <{committer.email}>",
            message=commit.message,
            timestamp=committer.date,
        )


class GithubBranchHead(BaseModel):
    commit: GithubCommit


GithubCommits = TypeAdapter(list[GithubCommit])


class CommitsAPIParams(TypedDict):
    sha: str
    page: int


class ApiError(BaseModel):
    message: str
    documentation_url: str
    status: str


def github_api_request(path: str, params: CommitsAPIParams | None = None) -> bytes:
    url = "/".join([GH_API_BASE, path])
    response = get(
        # TODO: there has to be a nice way to deal with typed dicts
        url,
        headers=GH_API_HDRS,
        params=cast(dict[str, int | str] | None, params),
    )
    if not response.ok:
        msg = f"request to {url} returned {response.status_code}"
        try:
            api_err = ApiError.model_validate_json(response.content)
            msg += f"\nmessage: {api_err.message}\n"
            if doc_url := api_err.documentation_url:
                msg += f"\ndocumentation_url: {doc_url}"
        except ValidationError as err:
            msg += f"\nmessage: {response.text}\n"
            raise ValueError(msg) from err
    return response.content


def github_latest_ref_commit(chan: Channel) -> Commit:
    resp = github_api_request(f"repos/{chan.github}/branches/{chan.ref}")
    bh = GithubBranchHead.model_validate_json(resp)
    return bh.commit.to_commit()


def github_commit(proj: str, sha: str) -> Commit:
    resp = github_api_request(f"repos/{proj}/commits/{sha}")
    return GithubCommit.model_validate_json(resp).to_commit()


def github_rev_commits(chan: Channel, n: int) -> Iterator[Commit]:
    path = f"repos/{chan.github}/commits"
    params: CommitsAPIParams = {"sha": chan.ref, "page": 1}
    request = lambda: GithubCommits.validate_json(
        github_api_request(path, params=params)
    )
    commits = (gc.to_commit() for gc in request())
    while n:
        try:
            yield next(commits)
        except StopIteration:
            params["page"] += 1
            commits = (gc.to_commit() for gc in request())
            yield next(commits)
        n -= 1


class GithubFileComparison(BaseModel):
    status: Literal["added", "removed", "modified", "renamed"]
    filename: str
    previous_filename: str | None = None
    additions: int
    deletions: int
    changes: int


class GithubRevComparison(BaseModel):
    files: list[GithubFileComparison]


def github_compare_revisions(proj: str, ref1: str, ref2: str) -> GithubRevComparison:
    path = f"repos/{proj}/compare/{ref1}...{ref2}"
    resp = github_api_request(path)
    return GithubRevComparison.model_validate_json(resp)
