_a = 0;
_b = 1;
_count = 0;
while (_count < 10) {
    print(_a);
    _next = _a + _b;
    _a = _b;
    _b = _next;
    _count = _count + 1;
}
