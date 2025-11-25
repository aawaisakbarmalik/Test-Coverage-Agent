from calc import add, div
from text_utils import word_count

def test_add_and_div():
    assert add(2, 3) == 5
    assert div(10, 2) == 5

def test_word_count():
    assert word_count("hello world, again!") == 3
