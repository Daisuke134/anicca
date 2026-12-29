"""Exercise the Foundation client alone or round-trip through the sibling Manager."""
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2]
ELDER = APP / "aniccaios/V13/Elder"
SERVER = APP.parents[2] / "models/manager/product/elder_week.py"

MAIN = r'''
import Foundation
let ids = try JSONDecoder().decode([String].self, from: Data(CommandLine.arguments[1].utf8))
let language = CommandLine.arguments[2]
let first = "2026-12-29"
func context(_ day: String, _ lang: String = language) -> ElderWeek? {
    ElderWeek(day: day, language: lang, consent: true, automatic: true, hard: false)
}
for (consent, automatic, hard) in [(false,true,false), (true,false,false), (true,true,true)] {
    precondition(ElderWeek(day: first, language: language, consent: consent,
                           automatic: automatic, hard: hard) == nil)
}
for bad in ["2026-02-29", "2026-04-31", "2026-1-01", "2026-01-01Z", "0000-01-01"] {
    precondition(context(bad) == nil)
}
precondition(context(first, "pt") == nil)
let now = context(first)!
if CommandLine.arguments.count == 3 {
    var days = [String]()
    let request = now.request(worry: "work", utcOffset: 540) { day in
        days.append(day)
        switch day {
        case "2026-12-22": return (0, 0, [0:false,1:false,2:false,3:false,4:false])
        case "2026-12-24": return (3, nil, [0:true,1:true,2:true,3:true,5:true])
        case "2026-12-27": return (nil, 2, [0:true,1:true,2:true,3:true,4:false])
        default: return (nil, nil, [0:true])
        }
    }
    precondition(days == (22...28).map { "2026-12-\($0)" })
    precondition(now.request(worry: "none", utcOffset: 0) { _ in (nil,nil,[:]) } == nil)
    for (worry, offset, minutes, deeds) in [("other",0,1,0), ("work",841,1,0),
                                           ("work",0,1441,0), ("work",0,1,-1)] {
        precondition(now.request(worry: worry, utcOffset: offset) { _ in (minutes,deeds,[:]) } == nil)
    }
    days = []
    _ = context("2026-03-10")!.request(worry: "none", utcOffset: -420) { day in
        days.append(day)
        return (1,nil,[:])
    }
    precondition(days == (3...9).map { "2026-03-0\($0)" })
    for day in 1...8 {
        days = []
        let result = context("0001-01-0\(day)")!.request(worry: "none", utcOffset: 0) { date in
            days.append(date)
            return (1,nil,[:])
        }
        if day <= 7 {
            guard result == nil && days.isEmpty else {
                fputs("Invalid history before year 1: \(days)\n", stderr)
                exit(1)
            }
        } else {
            precondition(result != nil && days == (1...7).map { "0001-01-0\($0)" })
        }
    }
    print(String(decoding: request!, as: UTF8.self))
} else {
    let reply = Data(CommandLine.arguments[3].utf8)
    let expected = Array(ids.prefix(7))
    let dates = [first,"2026-12-30","2026-12-31","2027-01-01","2027-01-02","2027-01-03","2027-01-04"]
    precondition(now.accepts(reply, requested: now, sermons: ids))
    precondition(!now.accepts(reply, requested: context("2026-12-28")!, sermons: ids))
    precondition(!context(dates[1])!.accepts(reply, requested: now, sermons: ids))
    let changed = context(first, language == "ja" ? "en" : "ja")!
    precondition(!now.accepts(reply, requested: changed, sermons: ids))
    for (index, day) in dates.enumerated() {
        let current = context(day)!
        precondition(current.sermon(in: reply, expectedStart: first, sermons: ids) { $0 == expected[index] } == expected[index])
        precondition(current.sermon(in: reply, expectedStart: first, sermons: ids) { _ in false } == nil)
    }
    for other in [context("2026-12-28")!, context("2027-01-05")!, changed] {
        precondition(other.sermon(in: reply, expectedStart: first, sermons: ids) { _ in true } == nil)
    }
    for text in CommandLine.arguments.dropFirst(4) {
        let bad = Data(text.utf8)
        precondition(!now.accepts(bad, requested: now, sermons: ids))
        precondition(now.sermon(in: bad, expectedStart: first, sermons: ids) { _ in true } == nil)
    }
}
'''


@unittest.skipUnless(shutil.which("swiftc"), "needs Swift")
class ElderWeekTest(unittest.TestCase):
    def test_week(self):
        source = (ELDER / "ElderPath.swift").read_text()
        ids = json.loads(re.search(r"static let sermons = (\[[^\]]+\])", source).group(1))
        self.assertEqual(len(set(ids)), 14)
        server = runpy.run_path(str(SERVER)) if SERVER.is_file() else None
        if server:
            self.assertEqual(set(server["TOPICS"]), set(ids))
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(MAIN)
            exe = Path(tmp) / "week"
            subprocess.run(["swiftc", ELDER / "ElderWeek.swift", main, "-o", exe], check=True)
            for lang in ("ja", "en", "es", "fr", "de", "pt-BR"):
                cmd = [exe, json.dumps(ids), lang]
                env = dict(os.environ, TZ="America/Los_Angeles")
                request = json.loads(subprocess.check_output(cmd, env=env))
                self.assertEqual(request, dict(language=lang, worry="work", hard=False, utc_offset=540,
                                               week=[dict(minutes=0, deed=0, kept=0), None,
                                                     dict(minutes=3, deed=None, kept=None), None, None,
                                                     dict(minutes=None, deed=1, kept=4), None]))
                reply = dict(start="2026-12-29", language=lang, sermons=ids[:7])
                if server:
                    server["week_prompt"](request)
                    reply = server["week_reply"](json.dumps(dict(sermons=ids[:7])),
                                                 start=reply["start"], language=lang)
                bad = [dict(reply, text="generated"), dict(reply, start="2026-02-29"),
                       dict(reply, language=None), dict(reply, start="2026-12-30")]
                bad += [dict(reply, sermons=names) for names in
                        (ids[:6], ids[:8], ids[:6]+[ids[0]], ids[:6]+["unknown"], ids[:6]+[1])]
                duplicate = '{"language":"xx",' + json.dumps(reply)[1:]
                trailing = json.dumps(reply)[:-1] + ',"language":"xx"}'
                subprocess.run(cmd + [json.dumps(reply), "{", duplicate, trailing, *map(json.dumps, bad)],
                               env=env, check=True)
