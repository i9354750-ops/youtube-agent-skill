"""Regression tests for the Python tools. Standard library only.

    python3 -m unittest discover tests

The English figures below are what the tools printed before Darija support was added, so a change
to them means English scoring moved. The Darija cases check that Arabic-script and Latin-letter
Darija are read at all; they do not claim the scores predict anything.
"""
import importlib.util, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load(rel, name):
    path = os.path.join(ROOT, rel)
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

hookscore = load("skills/yt-script/hookscore.py", "hookscore")
title = load("skills/yt-package/title.py", "title")
deadair = load("skills/yt-edit/deadair.py", "deadair")
chapters = load("skills/yt-chapters/chapters.py", "chapters")


class EnglishUnchanged(unittest.TestCase):
    HOOKS = [
        ("You are losing 40% of viewers in the first 30 seconds and here is why", 54, "The Statistic"),
        ("Why nobody watches your first 10 videos?", 53, "The Question"),
        ("I spent 90 days posting every single day on YouTube", 39, "I Tried It"),
        ("Hey guys welcome back to the channel, today we dive in", 25, "Unclassified"),
        ("This amazing secret will change everything", 18, "Unclassified"),
    ]

    def test_hook_verdicts(self):
        for hook, verdict, formula in self.HOOKS:
            _, v, name, _ = hookscore.score(hook)
            self.assertEqual((v, name), (verdict, formula), hook)

    def test_title_scores(self):
        cases = [("How to edit faster?", 98, ["no-number"]),
                 ("I Tried Posting Every Day for 30 Days", 94, ["duplicate"]),
                 ("The ULTIMATE Guide To EVERYTHING You Need", 70, ["mobile", "vague", "no-number"])]
        for t, score, issues in cases:
            r = title.check(t, "30 DAYS")
            self.assertEqual((r["score"], [i[0] for i in r["issues"]]), (score, issues), t)


class Darija(unittest.TestCase):
    def test_arabic_script_has_words(self):
        parts, *_ = hookscore.score("ثلاثة ديال الأخطاء كيديرهوم كاع اللي بداو اليوتيوب")
        self.assertGreater(parts["BREVITY"], 0)

    def test_both_scripts_score_alike(self):
        ar = hookscore.score("علاش الفيديوهات ديالك ما كيتشافوش؟ كاينة غلطة وحدة كتديرها فـ 30 ثانية اللولة")
        la = hookscore.score("3lach lvideos dyalk ma katchafch? kayna ghalta wa7da katdirha f 30 tanya lowla")
        self.assertEqual(ar[1], la[1])
        self.assertEqual(ar[2], la[2])

    def test_greeting_is_not_address(self):
        parts, _, name, _ = hookscore.score("السلام عليكم ومرحبا بيكم فالقناة ديالي، اليوم غادي نهضرو على اليوتيوب")
        self.assertEqual(parts["ADDRESS"], 26)
        self.assertEqual(name, "Unclassified")

    def test_formulas(self):
        cases = [("كلشي كيقول ليك پوستي كل نهار، وهادشي غالط", "Contrarian Flip"),
                 ("جربت لمدة 30 يوم نپوسطي كل نهار فاليوتيوب", "I Tried It"),
                 ("ما تپوبليش الفيديو قبل ما تشوف هاد الحاجة", "The Warning"),
                 ("ila konti katbda f youtube, hadi lik", "The Direct Address"),
                 ("3 أخطاء كيديرهوم كاع اللي بداو", "The List")]
        for hook, formula in cases:
            self.assertEqual(hookscore.classify(hook)[0], formula, hook)

    def test_title(self):
        r = title.check("علاش ما كيتشافوش الفيديوهات ديالك؟", "غلطة كبيرة")
        kinds = [i[0] for i in r["issues"]]
        self.assertNotIn("front-load", kinds)
        self.assertIn("open question in the title", r["good"])
        self.assertIn("vague", [i[0] for i in title.check("هاد الفيديو خطير بزاف")["issues"]])

    def test_filler_and_retake(self):
        for cue in ["إيه، يعني", "ya3ni safi", "واخا"]:
            self.assertTrue(deadair.FILLER_ONLY.match(cue), cue)
        self.assertFalse(deadair.FILLER_ONLY.match("يعني هادي هي الغلطة"))
        self.assertEqual(deadair.norm("اليوم غادي نوريكم")[:3], ["اليوم", "غادي", "نوريكم"])

    def test_chapter_keywords_skip_function_words(self):
        kw = chapters.keywords("ديال غادي هادشي الصورة المصغرة dyal ghadi thumbnail")
        self.assertEqual(kw, {"الصورة", "المصغرة", "thumbnail"})


if __name__ == "__main__":
    unittest.main()
