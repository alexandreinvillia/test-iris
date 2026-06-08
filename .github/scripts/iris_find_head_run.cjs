module.exports = async ({ github, context, core }) => {
  const owner = context.repo.owner;
  const repo = context.repo.repo;
  const headSha = context.payload.pull_request.head.sha;
  const currentRunId = Number(process.env.GITHUB_RUN_ID);

  const runs = await github.paginate(github.rest.actions.listWorkflowRunsForRepo, {
    owner,
    repo,
    head_sha: headSha,
    status: "completed",
    per_page: 100,
  });

  const best = runs
    .filter((r) => r.id !== currentRunId && r.conclusion === "success" && r.artifacts_url)
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];

  if (!best) {
    core.info("No successful head run with artifacts was found.");
    core.setOutput("run_id", "");
    return;
  }

  core.info(`Using head run id ${best.id} from workflow ${best.name}`);
  core.setOutput("run_id", String(best.id));
};
