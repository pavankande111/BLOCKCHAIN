import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  Vote,
  ShieldAlert,
  FileCheck2,
  Award,
  RotateCcw,
  ChevronRight,
} from 'lucide-react';
import { api } from './api';
import StepVote from './components/StepVote';
import StepProtection from './components/StepProtection';
import StepVerify from './components/StepVerify';
import StepResults from './components/StepResults';

const STEPS = [
  { id: 1, title: '1. Cast a Vote', subtitle: 'Vote safely & secretly', icon: Vote },
  { id: 2, title: '2. Rules & Protection', subtitle: 'See hacks get blocked', icon: ShieldAlert },
  { id: 3, title: '3. Public Check', subtitle: 'Verify without peeking', icon: FileCheck2 },
  { id: 4, title: '4. Count Results', subtitle: '4-of-7 officers unlock', icon: Award },
];

const FRIENDLY_SCENARIOS = {
  urban_municipal: 'City Municipal Election',
  rural_panchayat: 'Village Panchayat (Weak Internet)',
  overseas_remote: 'University & Overseas Voting',
  high_risk: 'High-Risk (Under Cyber Attack)',
};

export default function App() {
  const [data, setData] = useState(null);
  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState(null);
  const [error, setError] = useState('');

  const notify = (text, tone = 'success') => {
    setToast({ text, tone });
    setTimeout(() => setToast(null), 4000);
  };

  const refresh = async () => {
    try {
      const d = await api.getDashboard();
      setData(d);
      setError('');
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleScenario = async (scenarioId) => {
    setBusy(true);
    try {
      const d = await api.switchScenario(scenarioId, 8);
      setData(d);
      notify(`Loaded: ${FRIENDLY_SCENARIOS[scenarioId] || d.scenario.name}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const handleReset = () => handleScenario(data?.scenario?.id || 'urban_municipal');

  const handleCastVote = async (payload) => {
    setBusy(true);
    try {
      const res = await api.castVote(payload);
      await refresh();
      if (res.accepted) {
        notify('Vote accepted and safely locked!');
      } else {
        notify('Suspicious vote blocked by security!', 'warn');
      }
      return res;
    } catch (e) {
      setError(e.message);
      return null;
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterVoter = async (voterId) => {
    setBusy(true);
    try {
      const res = await api.registerVoter(voterId);
      await refresh();
      notify(`Voter ${res.voter_id} registered!`);
      return res;
    } finally {
      setBusy(false);
    }
  };

  const handleSimulate = async (count) => {
    setBusy(true);
    try {
      const res = await api.simulateTraffic(count);
      await refresh();
      notify(`Added ${res.accepted} valid votes (${res.rejected} invalid attempts blocked).`);
    } finally {
      setBusy(false);
    }
  };

  const handleAdvanceTime = async (hours) => {
    setBusy(true);
    try {
      const res = await api.advanceGovernance(hours);
      await refresh();
      if (res.extension_triggered_now) {
        notify('Low turnout detected (<65%)! Voting time automatically extended by +6 hours.');
      } else {
        notify(`Voting clock moved forward (${res.elapsed_hours}h of ${res.window_hours}h).`);
      }
    } finally {
      setBusy(false);
    }
  };

  const handleAttack = async (attackType) => {
    setBusy(true);
    try {
      const res = await api.injectAttack(attackType);
      await refresh();
      if (attackType === 'restore') {
        notify('All servers restored to healthy state.');
      } else {
        notify('Attack caught and blocked automatically!', 'warn');
      }
      return res;
    } finally {
      setBusy(false);
    }
  };

  const handleTally = async (authorityIds) => {
    setBusy(true);
    try {
      return await api.tallyVotes(authorityIds);
    } finally {
      setBusy(false);
    }
  };

  if (!data) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center p-6">
        <div className="text-center space-y-2">
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-sm font-medium text-slate-600">
            {error ? `Error: ${error}` : 'Starting Secure Election System...'}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* Clean White Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-sm">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900 leading-tight">
                Quantum-Safe Digital Voting
              </h1>
              <p className="text-xs text-slate-500">
                Simple interactive demo · Secret ballots · Live public verification
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={data.scenario.id}
              onChange={(e) => handleScenario(e.target.value)}
              disabled={busy}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {data.available_scenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  {FRIENDLY_SCENARIOS[s.id] || s.name}
                </option>
              ))}
            </select>
            <button
              onClick={handleReset}
              disabled={busy}
              title="Reset Election Demo"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-100 px-3 py-2 text-xs font-medium text-slate-700 cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset
            </button>
          </div>
        </div>

        {/* Simple 4-Step Guided Stepper */}
        <div className="max-w-5xl mx-auto px-4 sm:px-6 pb-3">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {STEPS.map((s) => {
              const Icon = s.icon;
              const active = step === s.id;
              return (
                <button
                  key={s.id}
                  onClick={() => setStep(s.id)}
                  className={`flex items-center gap-2.5 p-2.5 rounded-xl border text-left transition cursor-pointer ${
                    active
                      ? 'bg-blue-50 border-blue-600 text-blue-900 shadow-xs'
                      : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <div
                    className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${
                      active ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-bold truncate">{s.title}</div>
                    <div className="text-[11px] text-slate-500 truncate">{s.subtitle}</div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </header>

      {/* Simple Summary Strip */}
      <div className="bg-white border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
          <div className="flex flex-wrap items-center gap-4">
            <span>
              <strong className="text-slate-900">{data.governance.votes_cast}</strong> of{' '}
              <strong className="text-slate-900">{data.governance.registered_voters}</strong> voters voted ({data.governance.turnout_pct}%)
            </span>
            <span>
              Voting Window: <strong className="text-slate-900">{data.governance.window_hours} hours</strong>
              {data.governance.extensions_applied > 0 && (
                <span className="ml-1.5 px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold text-[11px]">
                  Auto-Extended
                </span>
              )}
            </span>
            <span>
              Attacks Blocked:{' '}
              <strong className="text-rose-600">
                {data.stats.rejected_auth + data.stats.rejected_replay + data.stats.rejected_zkp}
              </strong>
            </span>
          </div>
          {step < 4 && (
            <button
              onClick={() => setStep(step + 1)}
              className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-700 font-semibold cursor-pointer"
            >
              Next Step <ChevronRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Main Page */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-6">
        {error && (
          <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}
        {toast && (
          <div
            className={`mb-4 rounded-xl border px-4 py-3 text-sm font-medium ${
              toast.tone === 'warn'
                ? 'bg-amber-50 border-amber-200 text-amber-900'
                : 'bg-emerald-50 border-emerald-200 text-emerald-900'
            }`}
          >
            {toast.text}
          </div>
        )}

        {step === 1 && (
          <StepVote
            data={data}
            onCastVote={handleCastVote}
            onRegisterVoter={handleRegisterVoter}
            busy={busy}
          />
        )}
        {step === 2 && (
          <StepProtection
            data={data}
            onSimulate={handleSimulate}
            onAdvanceTime={handleAdvanceTime}
            onAttack={handleAttack}
            busy={busy}
          />
        )}
        {step === 3 && (
          <StepVerify data={data} onVerifyProof={api.verifyAuditProof} />
        )}
        {step === 4 && (
          <StepResults data={data} onTally={handleTally} busy={busy} />
        )}
      </main>
    </div>
  );
}
