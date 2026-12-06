import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import evidence_review as e


class EvidenceReviewTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        r=self.root
        a.dump(r/"proyecto.json",{"total_frames":24})
        a.dump(r/"recursos.json",[])
        scenes=[dict(id="B",inicio=0,fin=24)]
        a.dump(r/"escenas.json",scenes)
        a.dump(r/"cues.json",[dict(escena="B",tipo="narrado",texto="Figura",frame=5,fin=24)])
        (r/"output").mkdir()
        (r/"output/candidato.mp4").write_bytes(b"synthetic fixture")
        self.master=a.sha(r/"output/candidato.mp4")
        a.dump(r/"output/render.json",dict(candidate_sha256=self.master,input_sha256="fixture"))
        (r/"fixture.txt").write_text("Synthetic evidence, not an inspection")
        self.refs={"fixture.txt":a.sha(r/"fixture.txt")}
        checks=[dict(id=i,escena=sid,estado="CONFORME",responsable="fixture",metodo="test",
                     observacion="fixture "+i+str(sid),evidencia=["fixture.txt"]) for i,sid in a.expected_checks(scenes)]
        a.dump(r/"qa.json",dict(candidate_sha256=self.master,input_sha256="fixture",checks=checks))
        for rel in e.DIAGNOSTICS: a.dump(r/rel,{"fixture":True})
        self.review=e.prepare(r)

    def complete(self):
        for row in self.review["controles"]: row.update(estado="REVISADO",evidencia_sha256=self.refs.copy())
        for row in self.review["cues"]: row.update(estado="ESCUCHADO",voz_frame=5,rotulo_frame=5,responsable="fixture",observacion="synthetic",evidencia_sha256=self.refs.copy())
        for row in self.review["diagnosticos"]: row.update(estado="REVISADO",responsable="fixture",observacion="synthetic")
        self.save()

    def save(self): a.dump(self.root/e.REVIEW,self.review)

    def test_pending_and_no_overwrite(self):
        with self.assertRaises(ValueError): e.verify(self.root)
        with self.assertRaises(ValueError): e.prepare(self.root)

    def test_complete_fixture(self):
        self.complete()
        self.assertEqual(e.verify(self.root)["estado"],"REGISTROS_COMPLETOS")

    def test_missing_control(self):
        self.complete(); self.review["controles"].pop(); self.save()
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_generic_repeated_notes(self):
        self.complete()
        qa=a.load(self.root/"qa.json")
        for row in qa["checks"]: row["observacion"]="generic"
        a.dump(self.root/"qa.json",qa)
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_stale_evidence(self):
        self.complete(); (self.root/"fixture.txt").write_text("changed")
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_missing_cue(self):
        self.complete(); self.review["cues"]=[]; self.save()
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_cue_drift(self):
        self.complete(); self.review["cues"][0]["rotulo_frame"]=12; self.save()
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_stale_diagnostics(self):
        self.complete(); a.dump(self.root/e.DIAGNOSTICS[0],{"changed":True})
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_wrong_candidate(self):
        self.complete(); self.review["candidate_sha256"]="wrong"; self.save()
        with self.assertRaises(ValueError): e.verify(self.root)

    def test_automatic_report_not_specific_evidence(self):
        self.complete()
        rel=e.DIAGNOSTICS[0]
        self.review["cues"][0]["evidencia_sha256"]={rel:a.sha(self.root/rel)}
        self.save()
        with self.assertRaises(ValueError): e.verify(self.root)


if __name__=="__main__": unittest.main()
