"""Run phase ١ and print where it stops and what it names. Read-only: it writes no cell and no value."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import phase1  # noqa: E402

NAMES = {"load": "المحمّل", "key": "المفتاح", "tick_zero": "التكة صفر"}


def main(argv):
    path = phase1.DRAFT
    if len(argv) > 1:
        path = argv[1]
    result = phase1.run(path)
    print("المرحلة ١ — مسار التوليد")
    print("الحمولة: %s (%s)" % (os.path.relpath(result.payload_path, ROOT), result.version))
    print("")
    for i, step in enumerate(result.steps, 1):
        head = "%d. %s" % (i, NAMES.get(step.name, step.name))
        if step.ok:
            print("%s: تمام" % head)
            continue
        print("%s: مرفوض — %d" % (head, len(step.blockers)))
        for b in step.blockers:
            extra = ""
            if b.get("absent_from"):
                extra = " (غايب من: %s)" % " و".join(b["absent_from"])
            print("   - %s%s — %s" % (b["name"], extra, b["source"]))
    print("")
    print("النتيجة: %d خلية." % result.cells)
    if result.blocked:
        print("المسار وقف عند: %s. مفيش قيمة افتراضية ومفيش خلية بديلة." % NAMES.get(result.stopped_at, result.stopped_at))
        print("اللي المرحلة ١ محتاجاه (%d):" % len(result.needs()))
        for b in result.needs():
            print("   - %s" % b["name"])
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
