"""Run DuetAudio's actual callbacks and timers with a controllable recognition request."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/DuetAudio.swift"

HOST = """
import Foundation
final class Device {
    var stops=0, removals=0, ends=0
    func stop(){ stops+=1 }
    var inputNode: Device { self }
    func removeTap(onBus:Int){ removals+=1 }
    func cancel(){}
    func endAudio(){ ends+=1 }
}
@MainActor final class Audio {
    var errorMessage:String?, turn=UUID(), partial=""
    var busy=false, speaking=false, listening=true
    var onCaptureEnd: ((String?)->Void)?, onTranscript: ((String)->Void)?
    let device=Device()
    var engine:Device?, recognition:Device?, recognizer:Device?, audioRequest:Device?
    var quietTimer:Task<Void,Never>?, capture:Task<Void,Never>?
    var completions=[String]()
    func deactivate(){}
    func start(){
        engine=device; audioRequest=device
        onCaptureEnd={ [weak self] in self?.completions.append($0 ?? "draft") }
    }
    func receive(_ id:UUID,_ text:String?,final:Bool=false, failed:Bool=false){
        let unavailable="unavailable"
"""
MAIN = """
}
@main struct Run {
    @MainActor static func main() async throws {
        let cases=["fast","lateJA","lateEN","quote","timeout","error","restart","manual"]
        let calls=cases.map { _ in Audio() }
        let ids=calls.map { $0.turn }
        for (i,a) in calls.enumerated() {
            a.start()
            if cases[i]=="manual" { a.onCaptureEnd=nil }
            a.receive(ids[i],i==3 ? "通話を終了して" : (i==2 ? "end the" : "通話を"))
            if i==0 { a.receive(ids[i],"通話終了",final:true) }
        }
        try await Task.sleep(for:.milliseconds(1400))
        for i in 1...6 {
            let a=calls[i], d=a.device
            print(cases[i],a.completions.isEmpty && d.stops==1 && d.removals==1 && d.ends==1)
            a.receive(ids[i],"further partial")
        }
        let lines=["通話終了","通話を終了して","end the call","通話を終了してと言われた"]
        for i in 1...3 {
            calls[i].receive(ids[i],lines[i],final:true)
            calls[i].receive(ids[i],"duplicate",final:true)
        }
        calls[5].receive(ids[5],nil,failed:true)
        calls[6].stopListening()
        calls[6].start()
        calls[6].receive(ids[6],"old",final:true)
        try await Task.sleep(for:.milliseconds(1500))
        calls[4].receive(ids[4],"expired",final:true)
        try await Task.sleep(for:.milliseconds(50))
        for (i,a) in calls.enumerated() {
            let expected = i<4 ? [lines[i]] : (i<6 ? ["draft"] : [])
            print(cases[i],a.completions==expected && a.device.stops==(i==7 ? 0 : 1)
                && a.device.ends==((i==0 || i==7) ? 0 : 1))
        }
    }
}
"""


class Boundary(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler unavailable")
    def test_wait_for_final(self):
        s = SOURCE.read_text()
        begin = s.index("                Task { @MainActor [weak self] in", s.index("recognizer.recognitionTask"))
        end = s.index("\n            }\n            engine.prepare()", begin)
        code = HOST + s[begin:end] + "\n    }\n"
        code += s[s.index("    private func armQuietTimer"):s.index("    func speak(")] + MAIN
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "Boundary.swift"
            src.write_text(code)
            exe = Path(tmp) / "check"
            subprocess.run(["swiftc", "-parse-as-library", str(src), "-o", str(exe)], check=True, timeout=90)
            out = subprocess.check_output([str(exe)], text=True, timeout=15)
        self.assertEqual(14, len(out.splitlines()))
        self.assertNotIn("false", out)
