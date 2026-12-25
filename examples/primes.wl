_n = 2;
while (_n < 30) {
    _isPrime = 1;
    _divisor = 2;
    while (_divisor * _divisor <= _n) {
        _remainder = _n;
        while (_divisor <= _remainder) {
            _remainder = _remainder - _divisor;
        }
        while (_remainder == 0) {
            _isPrime = 0;
            break;
        }
        _divisor = _divisor + 1;
    }
    while (_isPrime == 1) {
        print(_n);
        break;
    }
    _n = _n + 1;
}
