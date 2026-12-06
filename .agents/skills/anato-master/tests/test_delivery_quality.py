import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import anato as a
import delivery_quality as q


class DeliveryQuality(unittest.TestCase):
    def test_ssim_coverage(self):
        self.assertEqual(q.ssim_values("n:1 All:0.98\nn:2 All:1.0",2),[.98,1.])
        for raw,n in [("All:0.98",2),("All:1.2",1),("All:nan",1)]:
            with self.assertRaises(ValueError): q.ssim_values(raw,n)

    def test_local_difference(self):
        master=np.zeros((10,10,3),dtype=np.uint8)
        self.assertEqual(q.difference(master,master),dict(mae=0.,fraccion_error_32=0.))
        copy=master.copy(); copy[:5]=255
        self.assertEqual(q.difference(master,copy),dict(mae=127.5,fraccion_error_32=.5))

    def test_nonmatching_regions(self):
        with self.assertRaises(ValueError): q.difference(np.zeros((5,5,3)),np.zeros((4,5,3)))

    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        r=self.root; (r/"output").mkdir()
        (r/q.MASTER).write_bytes(b"master fixture")
        (r/q.COPY).write_bytes(b"copy fixture")
        (r/"proof.txt").write_text("synthetic fixture, no visual certification")
        a.dump(r/q.REPORT,dict(master_sha256=a.sha(r/q.MASTER),copy_sha256=a.sha(r/q.COPY),
                               ssim_por_escena=[dict(escena="B1"),dict(escena="B2")]))
        q.prepare(r)

    def complete(self):
        r=self.root; data=a.load(r/q.REVIEW)
        for row in data["escenas"]:
            row.update(estado="CONFORME",responsable="fixture",observacion="fixture "+row["escena"],
                       evidencia_sha256={"proof.txt":a.sha(r/"proof.txt")})
        a.dump(r/q.REVIEW,data)
        return data

    def test_pending_and_no_overwrite(self):
        with self.assertRaises(ValueError): q.verify(self.root)
        with self.assertRaises(ValueError): q.prepare(self.root)

    def test_complete_fixture(self):
        self.complete()
        self.assertEqual(q.verify(self.root)["estado"],"LISTO_PARA_REVISION_USUARIO")

    def test_missing_scene(self):
        data=self.complete(); data["escenas"].pop(); a.dump(self.root/q.REVIEW,data)
        with self.assertRaises(ValueError): q.verify(self.root)

    def test_altered_copy(self):
        self.complete(); (self.root/q.COPY).write_bytes(b"changed")
        with self.assertRaises(ValueError): q.verify(self.root)

    def test_altered_report(self):
        self.complete(); p=self.root/q.REPORT; p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError): q.verify(self.root)

    def test_altered_evidence(self):
        self.complete(); (self.root/"proof.txt").write_text("changed")
        with self.assertRaises(ValueError): q.verify(self.root)

    def test_duplicate_notes(self):
        data=self.complete(); data["escenas"][1]["observacion"]=data["escenas"][0]["observacion"]
        a.dump(self.root/q.REVIEW,data)
        with self.assertRaises(ValueError): q.verify(self.root)


if __name__=="__main__": unittest.main()
