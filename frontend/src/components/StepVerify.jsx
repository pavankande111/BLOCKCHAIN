import React, { useState } from 'react';
import { FileCheck2, CheckCircle2, EyeOff, Search } from 'lucide-react';

export default function StepVerify({ data, onVerifyProof }) {
  const records = data.audit_records || [];
  const [checked, setChecked] = useState(null);
  const [loadingId, setLoadingId] = useState('');

  const handleCheck = async (proofId) => {
    setLoadingId(proofId);
    try {
      const res = await onVerifyProof(proofId);
      setChecked(res);
    } finally {
      setLoadingId('');
    }
  };

  return (
    <div className="space-y-6">
      {/* Plain English Intro Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1">
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <FileCheck2 className="w-5 h-5 text-blue-600" />
            Public Verification Without Seeing Choices
          </h2>
          <p className="text-sm text-slate-600">
            Voters, journalists, or observers can click <strong>Verify Ballot</strong> on any vote receipt below to prove it is genuine and untouched—while keeping the chosen candidate 100% secret.
          </p>
        </div>
        <div className="rounded-xl bg-blue-50 border border-blue-200 px-4 py-3 text-xs text-blue-900 shrink-0">
          <div>
            <strong>{data.dag.ballot_vertices}</strong> Sealed Votes on Record
          </div>
          <div className="text-blue-700">Zero choices revealed</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Ballot Receipt Table */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900">Recent Sealed Vote Receipts</h3>
          <div className="overflow-x-auto max-h-96 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500 border-b border-slate-200 bg-white sticky top-0">
                <tr>
                  <th className="py-2.5 pr-3">Receipt ID</th>
                  <th className="py-2.5 pr-3">Servers Checked</th>
                  <th className="py-2.5 pr-3">Secret Choice</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((rec) => (
                  <tr key={rec.proof_id} className="hover:bg-slate-50">
                    <td className="py-3 pr-3 font-mono font-semibold text-slate-800">
                      {rec.proof_id}
                    </td>
                    <td className="py-3 pr-3 text-emerald-700 font-medium">
                      {rec.swarm_approvals} of {rec.swarm_total} agreed
                    </td>
                    <td className="py-3 pr-3 text-slate-400 inline-flex items-center gap-1">
                      <EyeOff className="w-3.5 h-3.5" /> Hidden
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => handleCheck(rec.proof_id)}
                        disabled={loadingId === rec.proof_id}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold cursor-pointer"
                      >
                        <Search className="w-3 h-3" />
                        Verify Ballot
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Verification Result Card */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900">Verification Result</h3>
          {!checked ? (
            <div className="py-12 text-center text-sm text-slate-500">
              Click <strong>Verify Ballot</strong> on any row to mathematically verify that the vote is real.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 flex items-start gap-3">
                <CheckCircle2 className="w-6 h-6 text-emerald-600 shrink-0 mt-0.5" />
                <div>
                  <div className="text-sm font-bold text-emerald-950">
                    {checked.zkp_mathematically_valid
                      ? 'Verified! 100% Real & Untouched Vote'
                      : 'Verification Failed'}
                  </div>
                  <p className="text-xs text-emerald-800 mt-1 leading-relaxed">
                    The math proof confirms this ballot came from an eligible voter and follows all rules—while keeping the candidate choice completely secret.
                  </p>
                </div>
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-2 text-xs text-slate-700">
                <div className="flex justify-between">
                  <span className="text-slate-500">Receipt Checked:</span>
                  <span className="font-mono font-semibold">{checked.proof_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Record Block:</span>
                  <span className="font-mono">{checked.vertex_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Candidate Revealed?</span>
                  <span className="font-bold text-blue-700">No (Always Secret)</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
