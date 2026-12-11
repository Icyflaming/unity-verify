"""Result collection shared by every checker."""


class Report(object):
    def __init__(self, name):
        self.name = name
        self.items = []

    def ok(self, label):
        self.items.append(("ok", label, None))

    def fail(self, label, detail=None):
        self.items.append(("fail", label, detail))

    def warn(self, label, detail=None):
        self.items.append(("warn", label, detail))

    @property
    def failures(self):
        return [i for i in self.items if i[0] == "fail"]

    @property
    def passes(self):
        return len([i for i in self.items if i[0] == "ok"])

    @property
    def warns(self):
        return len([i for i in self.items if i[0] == "warn"])

    def print(self, verbose=False):
        for level, label, detail in self.items:
            if level == "ok" and not verbose:
                continue
            mark = {"ok": "  OK  ", "warn": " WARN ", "fail": "  !!  "}[level]
            line = mark + label
            if detail:
                line += "\n        " + detail
            print(line)
