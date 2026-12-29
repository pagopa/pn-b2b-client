"""Selection rules for GitHub REST pull requests targeting develop."""


def branch_pulls(pulls, repository, branch):
    """Exclude forks with the same branch name, even for head-filtered searches."""
    for pull in pulls:
        head = pull['head']
        if not isinstance(head, dict):
            raise ValueError('Invalid GitHub pull request head')
        repo = head.get('repo')
        if repo is None:
            continue
        if not isinstance(repo, dict):
            raise ValueError('Invalid GitHub head repository')
        if repo.get('full_name') == f'pagopa/{repository}' and head['ref'] == branch:
            yield pull


def latest_merged_pull(pulls, repository, branch):
    # GitHub uses UTC timestamps. Results are not ordered by merge time.
    matching = branch_pulls(pulls, repository, branch)
    return max((pr for pr in matching if pr.get('merged_at')), key=lambda pr: pr['merged_at'], default=None)
