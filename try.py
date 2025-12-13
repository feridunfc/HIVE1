from core.utils.test_parser import TestFailureClassifier

sample = """
E   TypeError: unsupported operand type(s) for +: 'int' and 'str'
app.py:12: TypeError
"""

d = TestFailureClassifier.classify(sample)
print(d)
