const fs = require("fs");
const path = require("path");

function readTemplate(templatePath) {
  return fs.readFileSync(templatePath, "utf8");
}

function gateStatusText(gate) {
  if (gate === "pass") {
    return "✅ **Aprovado**";
  }
  if (gate === "fail") {
    return "❌ **Reprovado**";
  }
  return "⚠️ **Atenção**";
}

function buildRecommendations(data, gate) {
  const recs = [];
  const headCoverage = data.head?.coverage;
  const delta = data.delta;

  if (headCoverage == null) {
    recs.push("- Publique o artefato de cobertura do PR para permitir a analise completa.");
  }

  if (headCoverage != null && headCoverage < data.threshold) {
    recs.push(`- Aumente a cobertura do PR para pelo menos **${data.threshold}%**.`);
  }

  if (delta != null && delta < data.delta_threshold) {
    recs.push(`- Reduza a regressao de cobertura; delta atual **${delta}%** abaixo do limite **${data.delta_threshold}%**.`);
  }

  if (Array.isArray(data.head?.uncovered_methods) && data.head.uncovered_methods.length > 0) {
    recs.push("- Priorize testes unitarios e de integracao para os metodos nao cobertos listados abaixo.");
  }

  if (gate === "pass") {
    recs.push("- Gate aprovado. Mantenha o padrao de cobertura para as proximas alteracoes.");
  }

  if (recs.length === 0) {
    recs.push("- Nenhuma acao imediata necessaria com base nos artefatos disponiveis.");
  }

  return recs.join("\n");
}

function buildUncoveredMethods(data) {
  const methods = data.head?.uncovered_methods;
  if (!Array.isArray(methods) || methods.length === 0) {
    return "- Nenhum metodo nao coberto detectado no escopo alterado.";
  }
  return methods.map((m) => `- ${m}`).join("\n");
}

function renderTemplate(template, replacements) {
  let content = template;
  for (const [key, value] of Object.entries(replacements)) {
    content = content.replace(new RegExp(`{{${key}}}`, "g"), String(value));
  }
  return content;
}

function buildCommentBody(data, gate, reason) {
  const templatePath = path.resolve(".github/templates/iris-pr-comment-template.md");
  const template = readTemplate(templatePath);

  return renderTemplate(template, {
    gate_status: gateStatusText(gate),
    format: data.head?.format || "unavailable",
    pr_coverage: data.head?.coverage ?? "n/a",
    base_coverage: data.base?.coverage ?? "n/a",
    threshold: data.threshold,
    delta: data.delta ?? "n/a",
    delta_threshold: data.delta_threshold,
    uncovered_methods: buildUncoveredMethods(data),
    recommendations: buildRecommendations(data, gate),
    head_source: data.head?.source_file || "not found",
    base_source: data.base?.source_file || "not found",
    reason: reason || "n/a",
  });
}

module.exports = async ({ github, context }) => {
  const owner = context.repo.owner;
  const repo = context.repo.repo;
  const issue_number = context.payload.pull_request.number;
  const marker = "<!-- iris-coverage-report -->";

  const data = JSON.parse(fs.readFileSync("iris-coverage-result.json", "utf8"));
  const gate = process.env.EVAL_GATE;
  const reason = process.env.EVAL_REASON;
  const body = buildCommentBody(data, gate, reason);
  const comments = await github.paginate(github.rest.issues.listComments, {
    owner,
    repo,
    issue_number,
    per_page: 100,
  });

  const previous = comments.find((c) => c.user?.type === "Bot" && c.body?.includes(marker));
  if (previous) {
    await github.rest.issues.updateComment({
      owner,
      repo,
      comment_id: previous.id,
      body,
    });
    return;
  }

  await github.rest.issues.createComment({
    owner,
    repo,
    issue_number,
    body,
  });
};

module.exports.buildCommentBody = buildCommentBody;
