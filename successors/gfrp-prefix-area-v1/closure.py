"""Exact closure of scalar area differences in one observed prefix."""

from fractions import Fraction as Q


def close(size, pairs):
    w = [[None]*size for _ in range(size)]
    paths = [[None]*size for _ in range(size)]
    for i in range(size):
        w[i][i], paths[i][i] = Q(0), (i,)
        for j in range(i+1, size):
            lo, hi = pairs[i,j]
            w[i][j], w[j][i] = lo, -hi
            paths[i][j], paths[j][i] = (i,j), (j,i)
    for k in range(size):
        for i in range(size):
            for j in range(size):
                via = w[i][k]+w[k][j]
                if via > w[i][j]:
                    w[i][j] = via
                    paths[i][j] = paths[i][k][:-1]+paths[k][j]
        if any(w[i][i]>0 for i in range(size)):
            raise ValueError("inconsistent positive cycle in prefix bounds")
    return (w[0][-1], -w[-1][0]), paths[0][-1], paths[-1][0]


def forward(size, pairs):
    best = [Q(0)]
    for j in range(1, size):
        best.append(max(best[i]+pairs[i,j][0] for i in range(j)))
    return best[-1]
