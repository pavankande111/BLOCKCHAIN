import React, { useState } from 'react';
import { Clock, ShieldAlert, Users, Zap, RotateCcw, CheckCircle2 } from 'lucide-react';

export default function StepProtection({ data, onSimulate, onAdvanceTime, onAttack, busy }) {
  const { governance, twin } = data;
  const [attackMessage, setAttackMessage] = useState('');

  const runAttack = async (type, friendlyResult) => {
    const res = await onAttack(type);
    setAttackMessage(`${friendlyResult} (${JSON.stringify(res)})`);
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Smart Voting Clock (SASCG) */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-emerald-100 text-emerald-700 flex items-center justify-center">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Smart Auto-Extending Voting Clock</h2>
              <p className="text-xs text-slate-500">
                No human operator needed—rules adapt fairly on their own.
              </p>
            </div>
          </div>

          <p className="text-sm text-slate-600 leading-relaxed">
            If fewer than <strong>65%</strong> of registered voters have voted near closing time, the system automatically adds <strong>+6 extra hours</strong> so people in areas with slow internet don&apos;t get locked out.
          </p>

          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-2">
            <div className="flex justify-between text-xs font-semibold text-slate-700">
              <span>Current Turnout: {governance.turnout_pct}%</span>
              <span>Goal: 65%</span>
            </div>
            <div className="h-3 rounded-full bg-slate-200 overflow-hidden relative">
              <div
                className="h-full bg-blue-600 transition-all duration-500"
                style={{ width: `${Math.min(100, governance.turnout_pct)}%` }}
              />
              <div
                className="absolute top-0 bottom-0 w-0.5 bg-amber-500"
                style={{ left: '65%' }}
              />
            </div>
            <div className="flex justify-between text-xs text-slate-500 pt-1">
              <span>Time Passed: {governance.elapsed_hours} hrs</span>
              <span>Total Window: {governance.window_hours} hrs</span>
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => onAdvanceTime(7.5)}
              disabled={busy}
              className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-bold inline-flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <Clock className="w-4 h-4" />
              Simulate Near Closing Time
            </button>
            <button
              onClick={() => onSimulate(10)}
              disabled={busy}
              className="flex-1 py-2.5 px-4 rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-300 text-slate-800 text-xs font-bold inline-flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <Zap className="w-4 h-4 text-blue-600" />
              Add 10 Sample Voters
            </button>
          </div>
        </div>

        {/* Right: Cyber Attack Shield */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-rose-100 text-rose-700 flex items-center justify-center">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Test the AI Attack Shield</h2>
              <p className="text-xs text-slate-500">
                Click any attack below to see the AI detect and stop it automatically.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <button
              onClick={() =>
                runAttack('replay_burst', 'Blocked 3 people trying to vote twice!')
              }
              disabled={busy}
              className="p-3 rounded-xl border border-slate-200 bg-slate-50 hover:bg-rose-50 hover:border-rose-300 text-left transition cursor-pointer"
            >
              <div className="text-xs font-bold text-slate-900">Try Voting Twice (x3)</div>
              <div className="text-[11px] text-slate-500">Tests duplicate vote blocking</div>
            </button>

            <button
              onClick={() =>
                runAttack('spoof_burst', 'Stopped 3 fake fingerprint logins!')
              }
              disabled={busy}
              className="p-3 rounded-xl border border-slate-200 bg-slate-50 hover:bg-rose-50 hover:border-rose-300 text-left transition cursor-pointer"
            >
              <div className="text-xs font-bold text-slate-900">Fake Fingerprints (x3)</div>
              <div className="text-[11px] text-slate-500">Tests biometric protection</div>
            </button>

            <button
              onClick={() =>
                runAttack('tamper_burst', 'Caught 3 tampered ballots instantly!')
              }
              disabled={busy}
              className="p-3 rounded-xl border border-slate-200 bg-slate-50 hover:bg-rose-50 hover:border-rose-300 text-left transition cursor-pointer"
            >
              <div className="text-xs font-bold text-slate-900">Hacker Edits Ballot (x3)</div>
              <div className="text-[11px] text-slate-500">Tests Zero-Knowledge proof</div>
            </button>

            <button
              onClick={() =>
                runAttack('collusion', 'AI spotted 5 corrupt servers and kicked them out!')
              }
              disabled={busy}
              className="p-3 rounded-xl border border-rose-200 bg-rose-50 hover:bg-rose-100 text-left transition cursor-pointer"
            >
              <div className="text-xs font-bold text-rose-900">5 Corrupt Servers Collude</div>
              <div className="text-[11px] text-rose-700">Tests AI node isolation</div>
            </button>
          </div>

          {attackMessage && (
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-900 flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <span>{attackMessage}</span>
            </div>
          )}
        </div>
      </div>

      {/* Simple 64 Voting Servers View */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Users className="w-5 h-5 text-blue-600" />
            <div>
              <h3 className="text-base font-bold text-slate-900">
                64 Independent Voting Servers ({twin.active_validators} Healthy · {twin.isolated_validators} Kicked Out)
              </h3>
              <p className="text-xs text-slate-500">
                Green servers are trusted and active. If any server cheats, the AI turns it red and removes it without stopping the election.
              </p>
            </div>
          </div>
          {twin.isolated_validators > 0 && (
            <button
              onClick={() => runAttack('restore', 'All servers restored.')}
              disabled={busy}
              className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-300 text-xs font-semibold text-slate-800 inline-flex items-center gap-1.5 cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Restore Healthy Servers
            </button>
          )}
        </div>

        <div className="grid grid-cols-8 sm:grid-cols-16 gap-2">
          {(twin.validators || []).map((v) => {
            const isolated = v.status === 'ISOLATED';
            return (
              <div
                key={v.node_id}
                title={`${v.node_id}: ${v.status} (Trust ${Math.round(v.trust_score * 100)}%)`}
                className={`rounded-lg py-1.5 text-center text-[11px] font-semibold border ${
                  isolated
                    ? 'bg-rose-600 border-rose-700 text-white'
                    : 'bg-emerald-50 border-emerald-200 text-emerald-800'
                }`}
              >
                {v.node_id.replace('VAL-', '')}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
