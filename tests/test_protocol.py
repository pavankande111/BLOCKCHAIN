"""Comprehensive protocol & cryptographic verification suite."""

import unittest

from backend.config import CryptoConfig
from backend.crypto.biohash import BioHashEngine
from backend.crypto.homomorphic import HomomorphicVault
from backend.crypto.lattice_pq import LatticePQEngine
from backend.crypto.zkp import BallotZKPEngine
from backend.engine.orchestrator import ElectionOrchestrator


class TestQuantumVotingProtocol(unittest.TestCase):
    def test_lattice_kem_and_dilithium_signature(self):
        pq = LatticePQEngine(CryptoConfig())
        kp = pq.keygen()

        # KEM roundtrip
        ss1, ct = pq.kem_encapsulate(kp.seed_hex, kp.kem_pk)
        ss2 = pq.kem_decapsulate(kp.kem_sk, ct)
        self.assertEqual(ss1, ss2)

        # Dilithium signature valid & tamper-evident
        msg = b"GENESIS_ELECTION_BLOCK_2026"
        sig = pq.sign(kp, msg)
        self.assertTrue(pq.verify(kp.seed_hex, kp.sig_pk, msg, sig))
        self.assertFalse(pq.verify(kp.seed_hex, kp.sig_pk, b"TAMPERED_BLOCK", sig))

    def test_biohash_genuine_vs_impostor(self):
        pq = LatticePQEngine(CryptoConfig())
        bio = BioHashEngine(CryptoConfig(), pq)
        kp = pq.keygen()
        ident = bio.enroll_voter("VOTER-TEST", kp)

        genuine = bio.generate_raw_biometric("VOTER-TEST", noise_level=0.05)
        res_ok = bio.verify_voter(ident, genuine)
        self.assertTrue(res_ok["authenticated"])

        impostor = bio.generate_raw_biometric("ATTACKER", noise_level=0.01)
        res_bad = bio.verify_voter(ident, impostor)
        self.assertFalse(res_bad["authenticated"])

    def test_paillier_homomorphic_and_4_of_7_shamir(self):
        vault = HomomorphicVault(CryptoConfig())
        votes = [0, 2, 0, 1, 2, 0]  # Expected counts: [3, 1, 2]
        ciphers = [vault.encrypt_vote(v, 3)[0] for v in votes]
        agg = vault.homomorphic_aggregate(ciphers)

        # Less than 4 shards MUST fail
        with self.assertRaises(PermissionError):
            vault.decrypt_aggregate_tally(agg, 3, [1, 2, 3])

        # Any 4 of 7 shards MUST recover exact tally
        res_a = vault.decrypt_aggregate_tally(agg, 3, [1, 3, 5, 7])
        res_b = vault.decrypt_aggregate_tally(agg, 3, [2, 4, 6, 7])
        self.assertEqual(res_a["counts"], [3, 1, 2])
        self.assertEqual(res_b["counts"], [3, 1, 2])

    def test_zkp_soundness_and_tamper_detection(self):
        vault = HomomorphicVault(CryptoConfig())
        zkp = BallotZKPEngine()
        c, r = vault.encrypt_vote(1, 4)
        proof = zkp.generate_proof(c, r, 1, 4, vault.public_key, "CTX-1")
        self.assertTrue(zkp.verify_proof(c, proof, vault.public_key))

        # Tampered ciphertext must fail proof
        tampered_c = (c * 13) % vault.public_key.n2
        self.assertFalse(zkp.verify_proof(tampered_c, proof, vault.public_key))

    def test_end_to_end_orchestrator_and_sascg_extension(self):
        orch = ElectionOrchestrator("rural_panchayat")
        # Cast 3 honest votes
        for i in range(1, 4):
            r = orch.cast_vote(f"VOTER-{i:03d}", i % 3)
            self.assertTrue(r["accepted"])

        # Replay attempt by VOTER-001 must fail
        replay = orch.cast_vote("VOTER-001", 1)
        self.assertFalse(replay["accepted"])
        self.assertEqual(replay["stage"], "SASCG_GOVERNANCE")

        # Advance time to closing 3h window with turnout < 65% -> auto +6h extension
        adapt = orch.governance.evaluate_window_adaptation(advance_hours=8.0)
        self.assertTrue(adapt["extension_triggered_now"])
        self.assertEqual(adapt["window_hours"], 18)

        # Tally with 4 authorities must match exact cast votes ([1, 1, 1])
        tally = orch.tally_votes([1, 2, 4, 6])
        self.assertTrue(tally["success"])
        self.assertEqual(tally["total_tallied"], 3)

    def test_fastapi_routes_and_audit_verification(self):
        import backend.main as api_main

        h = api_main.health()
        self.assertEqual(h["status"], "ok")

        dash = api_main.get_dashboard()
        self.assertGreaterEqual(dash["dag"]["ballot_vertices"], 1)
        self.assertEqual(len(dash["authorities"]), 7)

        # Verify an audit proof from the Audit Chain
        proof_id = dash["audit_records"][0]["proof_id"]
        audit_res = api_main.verify_audit(proof_id)
        self.assertTrue(audit_res["zkp_mathematically_valid"])
        self.assertFalse(audit_res["plaintext_disclosed"])

        # Inject validator collusion and verify isolation
        atk = api_main.inject_attack(api_main.AttackRequest(attack_type="collusion"))
        self.assertEqual(atk["compromised_detected"], 5)


if __name__ == "__main__":
    unittest.main()
