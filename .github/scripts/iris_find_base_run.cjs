module.exports = async ({ github, context, core }) => {
  const owner = context.repo.owner;
  const repo = context.repo.repo;
  const baseBranch = context.payload.pull_request.base.ref;

  const runs = await github.paginate(github.rest.actions.listWorkflowRunsForRepo, {
    owner,
    repo,
    branch: baseBranch,
    status: "completed",
    event: "push",
    per_page: 100,
  });

  const best = runs
    .filter((r) => r.conclusion === "success" && r.artifacts_url)
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];

  if (!best) {
    core.info("No successful base run with artifacts was found.");
    core.setOutput("run_id", "");
    return;
  }

  core.info(`Using base run id ${best.id} from workflow ${best.name}`);
  core.setOutput("run_id", String(best.id));
};
