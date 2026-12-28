"""Small directed Decimal interval kernel for the likelihood certificates."""

from decimal import Context, Decimal as D, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN

ZERO = (D(0),D(0))
ONE = (D(1),D(1))
HALF = (D('0.5'),D('0.5'))
PI = (D('3.141592653589793238462643383279502884197169399375105820974944592307816406286'),
      D('3.141592653589793238462643383279502884197169399375105820974944592307816406287'))


class Arithmetic:
    def __init__(self, precision):
        self.down = Context(prec=precision,rounding=ROUND_FLOOR)
        self.up = Context(prec=precision,rounding=ROUND_CEILING)
        self.nearest = Context(prec=precision,rounding=ROUND_HALF_EVEN)

    def add(self,a,b):
        return self.down.add(a[0],b[0]),self.up.add(a[1],b[1])

    def subtract(self,a,b):
        return self.down.subtract(a[0],b[1]),self.up.subtract(a[1],b[0])

    def product(self,a,b):
        a0,a1 = a
        b0,b1 = b
        pairs = ((a0,b0),(a0,b1),(a1,b0),(a1,b1))
        return min(self.down.multiply(x,y) for x,y in pairs),max(self.up.multiply(x,y) for x,y in pairs)

    def positive_product(self,a,b):
        return self.down.multiply(a[0],b[0]),self.up.multiply(a[1],b[1])

    def scale(self,a,factor):
        return self.down.multiply(a[0],factor),self.up.multiply(a[1],factor)

    def quotient(self,a,b):
        if b[0]<=0:
            raise ValueError('positive interval denominator required')
        l = b[0] if a[0]<0 else b[1]
        u = b[1] if a[1]<0 else b[0]
        return self.down.divide(a[0],l),self.up.divide(a[1],u)

    def rational(self,lo,hi,den):
        return self.down.divide(D(lo),D(den)), self.up.divide(D(hi),D(den))

    def monotone(self,func,a):
        evaluate = getattr(self.nearest,func)
        l,u = map(evaluate,a)
        return self.nearest.next_minus(l),self.nearest.next_plus(u)

    def sqrt(self,a):
        if a[0]<0:
            raise ValueError('nonnegative interval square root required')
        l,u = self.monotone('sqrt',a)
        return max(D(0),l),u

    def exp(self,a):
        return self.monotone('exp',a)

    def log(self,a):
        if a[0]<=0:
            raise ValueError('positive interval log argument required')
        if a==ONE:
            return ZERO
        return self.monotone('ln',a)


def negate(a):
    return a[1].copy_negate(),a[0].copy_negate()


def absolute(a):
    if a[0]>=0:
        return a
    if a[1]<=0:
        return negate(a)
    return D(0),max(a[0].copy_abs(),a[1])


def square(arithmetic,a):
    return arithmetic.positive_product(absolute(a),absolute(a))
