import React, { useState } from 'react';
import {
  Fingerprint,
  UserPlus,
  CheckCircle2,
  XCircle,
  Lock,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

export default function StepVote({ data, onCastVote, onRegisterVoter, busy }) {
  const candidates = data.scenario.candidates || [];
  const voters = data.voters_sample || [];
  const firstEligible = voters.find((v) => !v.has_voted)?.voter_id || voters[0]?.voter_id || 'VOTER-001';

  const [voterId, setVoterId] = useState(firstEligible);
  const [newName, setNewName] = useState('');
  const [candidateIdx, setCandidateIdx] = useState(0);
  const [testMode, setTestMode] = useState('honest'); // honest | impostor | replay | tamper
  const [receipt, setReceipt] = useState(data.last_trace || null);
  const [showTech, setShowTech] = useState(false);

  const handleRegister = async (e) => {
    e.preventDefault();
    if (!newName.trim()) return;
    const res = await onRegisterVoter(newName.trim());
    setVoterId(res.voter_id);
    setNewName('');
  };

  const handleVote = async () => {
    const res = await onCastVote({
      voter_id: voterId,
      candidate_index: candidateIdx,
      biometric_noise: testMode === 'honest' ? 0.05 : 0.05,
      simulate_impostor: testMode === 'impostor',
      simulate_replay: testMode === 'replay',
      simulate_tamper_zkp: testMode === 'tamper',
    });
    setReceipt(res);
  };

  const plainSteps = receipt?.steps
    ? [
        {
          title: '1. Fingerprint Check',
          ok: receipt.steps[0]?.status === 'PASS',
          text:
            receipt.steps[0]?.status === 'PASS'
              ? 'Your fingerprint matched securely without storing your real fingerprint.'
              : 'Fingerprint did not match! Impostor blocked immediately.',
        },
        {
          title: '2. Voter Eligibility & Double-Vote Check',
          ok: receipt.steps[1]?.status === 'PASS',
          text:
            !receipt.steps[1]
              ? 'Stopped at previous check.'
              : receipt.steps[1]?.status === 'PASS'
              ? 'Confirmed you are registered and have not voted before.'
              : 'Blocked! This voter already voted or tried to replay a vote.',
        },
        {
          title: '3. Secret Ballot Lockbox',
          ok: receipt.steps[2]?.status === 'PASS' && receipt.steps[3]?.status === 'PASS',
          text:
            !receipt.steps[2]
              ? 'Stopped before ballot locking.'
              : receipt.steps[3]?.status === 'PASS'
              ? 'Your vote was scrambled into a locked box with a mathematical proof.'
              : 'Tampering detected! Mathematical proof caught the edited ballot.',
        },
        {
          title: '4. Saved on Tamper-Proof Record',
          ok: receipt.accepted,
          text: receipt.accepted
            ? `Saved permanently on the ledger (${receipt.vertex_id}). Nobody can change it or see your choice.`
            : 'Vote was NOT recorded because a security check failed.',
        },
      ]
    : [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left: Simple Voting Booth */}
      <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-6">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Cast a Secret Vote</h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Choose a voter, pick a candidate, and see how the system keeps your vote secret and safe.
          </p>
        </div>

        {/* Who is voting */}
        <div className="space-y-3">
          <label className="block text-sm font-semibold text-slate-800">
            Who is voting?
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <select
              value={voterId}
              onChange={(e) => setVoterId(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {voters.map((v) => (
                <option key={v.voter_id} value={v.voter_id}>
                  {v.voter_id} {v.has_voted ? '✓ Already Voted' : '• Ready to Vote'}
                </option>
              ))}
            </select>

            <form onSubmit={handleRegister} className="flex gap-2">
              <input
                type="text"
                placeholder="New voter name..."
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="submit"
                disabled={busy}
                className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-300 text-xs font-semibold text-slate-800 inline-flex items-center gap-1 cursor-pointer"
              >
                <UserPlus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          </div>
        </div>

        {/* Pick Candidate */}
        <div className="space-y-2.5">
          <label className="block text-sm font-semibold text-slate-800">
            Select your candidate
          </label>
          <div className="space-y-2">
            {candidates.map((c, idx) => (
              <button
                key={c}
                type="button"
                onClick={() => setCandidateIdx(idx)}
                className={`w-full text-left px-4 py-3.5 rounded-xl border transition flex items-center justify-between cursor-pointer ${
                  candidateIdx === idx
                    ? 'bg-blue-50 border-blue-600 text-blue-950 font-semibold'
                    : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
              >
                <span className="text-sm">{c}</span>
                <span
                  className={`w-5 h-5 rounded-full border-2 flex items-center justify-center ${
                    candidateIdx === idx ? 'border-blue-600 bg-blue-600' : 'border-slate-300'
                  }`}
                >
                  {candidateIdx === idx && <span className="w-2 h-2 rounded-full bg-white" />}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* Simple Demo Mode Selector */}
        <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-2.5">
          <div className="text-xs font-semibold text-slate-700 flex items-center gap-1.5">
            <Fingerprint className="w-4 h-4 text-blue-600" />
            Demo Behavior (Try normal voting or test a cheat!)
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { id: 'honest', label: 'Normal Voter' },
              { id: 'impostor', label: 'Fake Fingerprint' },
              { id: 'replay', label: 'Vote Twice' },
              { id: 'tamper', label: 'Hack Ballot' },
            ].map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => setTestMode(m.id)}
                className={`px-3 py-2 rounded-lg text-xs font-semibold border transition cursor-pointer ${
                  testMode === m.id
                    ? m.id === 'honest'
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-rose-600 text-white border-rose-600'
                    : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        <button
          onClick={handleVote}
          disabled={busy}
          className="w-full py-3.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-bold text-sm shadow-sm inline-flex items-center justify-center gap-2 transition cursor-pointer"
        >
          <Lock className="w-4 h-4" />
          Submit My Secret Vote
        </button>
      </div>

      {/* Right: Plain English Result */}
      <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-5">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-bold text-slate-900">What Happened?</h3>
          {receipt && (
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold ${
                receipt.accepted
                  ? 'bg-emerald-100 text-emerald-800'
                  : 'bg-rose-100 text-rose-800'
              }`}
            >
              {receipt.accepted ? 'Vote Accepted' : 'Blocked'}
            </span>
          )}
        </div>

        {!receipt ? (
          <div className="py-12 text-center text-sm text-slate-500">
            Click <strong>Submit My Secret Vote</strong> on the left to watch how your vote is checked, locked, and saved.
          </div>
        ) : (
          <div className="space-y-3">
            {plainSteps.map((s, idx) => (
              <div
                key={idx}
                className={`rounded-xl border p-3.5 flex items-start gap-3 ${
                  s.ok
                    ? 'bg-emerald-50/70 border-emerald-200'
                    : 'bg-rose-50/70 border-rose-200'
                }`}
              >
                {s.ok ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                ) : (
                  <XCircle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
                )}
                <div>
                  <div className="text-sm font-bold text-slate-900">{s.title}</div>
                  <div className="text-xs text-slate-700 mt-0.5 leading-relaxed">{s.text}</div>
                </div>
              </div>
            ))}

            {receipt.accepted && (
              <div className="rounded-xl bg-blue-50 border border-blue-200 p-4 text-xs text-blue-950 space-y-1">
                <div className="font-bold">Your Verification Receipt</div>
                <div>
                  Receipt ID: <strong className="font-mono">{receipt.audit_proof_id}</strong>
                </div>
                <div className="text-blue-700">
                  Use this receipt in <strong>Step 3 (Public Check)</strong> to confirm your vote was counted—without anyone seeing who you picked!
                </div>
              </div>
            )}

            {/* Optional Technical Accordion */}
            <button
              type="button"
              onClick={() => setShowTech(!showTech)}
              className="w-full flex items-center justify-between text-xs font-semibold text-slate-500 hover:text-slate-800 pt-2 cursor-pointer"
            >
              <span>Technical Proof Details (For Evaluators)</span>
              {showTech ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>

            {showTech && (
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 space-y-1.5 text-[11px] font-mono text-slate-700">
                {(receipt.steps || []).map((st, i) => (
                  <div key={i}>
                    <strong>{st.step}:</strong> {st.detail} ({st.duration_ms} ms)
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
