import React, { useState } from 'react';
import { KeyRound, Lock, Unlock, ShieldAlert, Award, ChevronDown, ChevronUp } from 'lucide-react';

export default function StepResults({ data, onTally, busy }) {
  const authorities = data.authorities || [];
  const [selectedIds, setSelectedIds] = useState([1, 2, 3]);
  const [result, setResult] = useState(null);
  const [showCompare, setShowCompare] = useState(false);

  const toggle = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleCount = async () => {
    const res = await onTally(selectedIds);
    setResult(res);
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: 7 Officers */}
        <div className="lg:col-span-6 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-amber-100 text-amber-700 flex items-center justify-center">
              <KeyRound className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                4-of-7 Key Officers Must Unlock Together
              </h2>
              <p className="text-xs text-slate-500">
                No single person can open the ballot box alone. Try clicking with 3 officers first, then try 4!
              </p>
            </div>
          </div>

          <div className="space-y-2">
            {authorities.map((auth) => {
              const active = selectedIds.includes(auth.authority_id);
              return (
                <button
                  key={auth.authority_id}
                  type="button"
                  onClick={() => toggle(auth.authority_id)}
                  className={`w-full text-left px-4 py-3 rounded-xl border transition flex items-center justify-between cursor-pointer ${
                    active
                      ? 'bg-blue-50 border-blue-600 text-blue-950'
                      : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <div>
                    <div className="text-sm font-semibold">{auth.name}</div>
                    <div className="text-xs text-slate-500">{auth.role}</div>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-lg text-xs font-bold ${
                      active ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {active ? 'Key Ready ✓' : 'Tap to Approve'}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center justify-between pt-2">
            <span className="text-xs font-semibold text-slate-600">
              Selected:{' '}
              <strong className={selectedIds.length >= 4 ? 'text-emerald-600' : 'text-rose-600'}>
                {selectedIds.length} of 7 officers
              </strong>{' '}
              (Need 4)
            </span>
            <button
              onClick={handleCount}
              disabled={busy}
              className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-bold text-sm inline-flex items-center gap-2 cursor-pointer"
            >
              {selectedIds.length >= 4 ? <Unlock className="w-4 h-4" /> : <Lock className="w-4 h-4" />}
              Count Final Votes
            </button>
          </div>
        </div>

        {/* Right: Results */}
        <div className="lg:col-span-6 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Award className="w-5 h-5 text-blue-600" />
            Final Election Results
          </h3>

          {!result ? (
            <div className="py-16 text-center text-sm text-slate-500">
              Click <strong>Count Final Votes</strong> on the left to test unlocking the final tally.
            </div>
          ) : !result.success ? (
            <div className="rounded-xl bg-amber-50 border border-amber-200 p-5 space-y-2 text-sm text-amber-950">
              <div className="flex items-center gap-2 font-bold text-amber-900">
                <ShieldAlert className="w-5 h-5 text-amber-600" />
                Locked! Not Enough Officers
              </div>
              <p className="text-xs leading-relaxed">
                Only <strong>{selectedIds.length}</strong> officers approved. At least <strong>4 officers</strong> must combine their keys to unlock the final count. Individual votes still stay secret!
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-xs text-emerald-900">
                <strong>Unlocked by {result.quorum_used.length} Officers!</strong> Total Verified Votes Counted:{' '}
                <strong>{result.total_tallied}</strong> (Individual votes were never opened).
              </div>

              <div className="space-y-3 pt-1">
                {result.results.map((r) => {
                  const pct =
                    result.total_tallied > 0
                      ? Math.round((r.votes / result.total_tallied) * 100)
                      : 0;
                  return (
                    <div key={r.candidate} className="space-y-1.5">
                      <div className="flex justify-between text-sm">
                        <span className="font-semibold text-slate-900">{r.candidate}</span>
                        <span className="font-bold text-blue-700">
                          {r.votes} votes ({pct}%)
                        </span>
                      </div>
                      <div className="h-3.5 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-blue-600 rounded-full transition-all duration-500"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Collapsible Simple Comparison vs Older Systems */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5">
        <button
          type="button"
          onClick={() => setShowCompare(!showCompare)}
          className="w-full flex items-center justify-between text-sm font-bold text-slate-800 cursor-pointer"
        >
          <span>How This Compares to Older Voting Blockchains (Research Results)</span>
          {showCompare ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>

        {showCompare && (
          <div className="overflow-x-auto mt-4">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-4">System</th>
                  <th className="py-2 pr-4">Login Accuracy</th>
                  <th className="py-2 pr-4">Fraud Detection</th>
                  <th className="py-2 pr-4">Speed (Lower is Better)</th>
                  <th className="py-2">Future Quantum Safe?</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data.benchmarks || []).map((b) => {
                  const ours = b.name.includes('Proposed');
                  return (
                    <tr key={b.name} className={ours ? 'bg-blue-50 font-bold text-blue-950' : 'text-slate-700'}>
                      <td className="py-2.5 pr-4">{ours ? 'Our System (CAF-IETS)' : b.name}</td>
                      <td className="py-2.5 pr-4">{b.auth_accuracy}%</td>
                      <td className="py-2.5 pr-4">{b.fraud_precision}%</td>
                      <td className="py-2.5 pr-4">{b.latency_s} sec</td>
                      <td className="py-2.5">{b.quantum_safe ? 'Yes ✓' : 'No'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
