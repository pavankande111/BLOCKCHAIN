const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || data.error || 'Request failed');
  }
  return data;
}

export const api = {
  getDashboard: () => request('/dashboard'),
  switchScenario: (scenarioId, seedVotes = 8) =>
    request('/scenario', {
      method: 'POST',
      body: JSON.stringify({ scenario_id: scenarioId, seed_votes: seedVotes }),
    }),
  registerVoter: (voterId) =>
    request('/voters/register', {
      method: 'POST',
      body: JSON.stringify({ voter_id: voterId }),
    }),
  castVote: (payload) =>
    request('/vote', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  simulateTraffic: (count = 8) =>
    request('/simulate', {
      method: 'POST',
      body: JSON.stringify({ count }),
    }),
  verifyAuditProof: (proofId) => request(`/audit/${encodeURIComponent(proofId)}`),
  tallyVotes: (authorityIds) =>
    request('/tally', {
      method: 'POST',
      body: JSON.stringify({ authority_ids: authorityIds }),
    }),
  advanceGovernance: (hours = 8.0) =>
    request('/governance/advance', {
      method: 'POST',
      body: JSON.stringify({ hours }),
    }),
  injectAttack: (attackType) =>
    request('/attack', {
      method: 'POST',
      body: JSON.stringify({ attack_type: attackType }),
    }),
};
