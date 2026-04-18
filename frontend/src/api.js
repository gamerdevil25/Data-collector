const API_BASE = "http://127.0.0.1:8000";

async function parseResponse(response) {
  const text = await response.text();
  const payload = text ? JSON.parse(text) : {};
  if (!response.ok) {
    const detail = Array.isArray(payload.detail) ? payload.detail.map((item) => item.msg).join(", ") : payload.detail;
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return payload;
}

async function request(path, payload) {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseResponse(response);
}

async function getJson(path) {
  const response = await fetch(`${API_BASE}${path}`);
  return parseResponse(response);
}

export const getHealth = () => getJson("/health");
export const ingestTopic = (topic, datasetTypes) => request("/ingest/topic", { topic, use_seed_if_empty: true, dataset_types: datasetTypes });
export const searchQuery = (query, topic, topK = 5) => request("/search/query", { query, topic, top_k: topK });
export const askAnswer = (question, topic, topK = 5) => request("/chat/answer", { question, topic, top_k: topK });
export const getAdminStats = (limit = 20) => getJson(`/admin/stats?limit=${limit}`);
export const getAdminTopics = () => getJson("/admin/topics");
export const getRecentArtifacts = (limit = 20) => getJson(`/admin/artifacts/recent?limit=${limit}`);
export const getTopicSummary = (topic) => getJson(`/admin/topics/${encodeURIComponent(topic)}`);
export const inspectIndex = (topic) => getJson(`/admin/indices/${encodeURIComponent(topic)}`);
export const getSourceCatalog = (datasetType = "", activeOnly = false) => getJson(`/sources/catalog?${datasetType ? `dataset_type=${encodeURIComponent(datasetType)}&` : ""}active_only=${activeOnly}`);
