# A398723 OEIS draft

Snapshot of the proposed OEIS entry supplied by Siddhartha Mahajan on
September 6, 2026. This records what was actually entered; the short list after
the fields records suggested next edits and is not part of the submission.

## NAME

Maximum population of an 8-connected still life contained in an n X n square
in Conway's Game of Life, with a dead exterior.

## DATA

```text
0, 4, 6, 8, 11, 18, 28, 32, 43, 53, 63, 76, 88, 102, 119, 134, 151, 170, 188, 210, 230, 251, 276, 299, 325
```

## OFFSET

```text
1,2
```

## COMMENTS

Two live cells are adjacent when they share an edge or a corner; all live cells
must belong to one component under this adjacency (a chess king can traverse
through the entire construction). Births immediately outside the square are
forbidden.

Further proved values are a(31) = 497, a(32) = 528, a(33) = 562, and a(39) =
782. The first unresolved term satisfies 349 <= a(26) <= 352.

Each exact result has both a connected stable witness and a matching upper
proof. The linked repository indexes the proof route and evidence for every
claimed exact value.

The problem appears as the Connected Maximum-density Still Life benchmark of
the Fourth Answer Set Programming Competition in 2013. It was used as one of
the problems in the verifiable track for CAISc 2026.

## REFERENCES

None entered.

## LINKS

```html
ASP Competition 2013, <a href="https://www.mat.unical.it/aspcomp2013/ConnectedMaximumDensityStillLife">Connected Maximum-density Still Life</a>.

G. Chu and P. J. Stuckey, <a href="https://doi.org/10.1016/j.artint.2012.02.001">A complete solution to the Maximum Density Still Life Problem</a>, Artificial Intelligence, 184-185 (2012), 1-16.

Conference For AI Scientists (CAISc) 2026, <a href="https://caisc2026.github.io/verifiable-problems/?problem=connected-still-life">Connected Still Life, Verifiable Problems Track</a>.

S. Mahajan, <a href="https://github.com/Siddhartha-Mahajan/connected-still-life/tree/v1.0.1">Maximum connected still lifes: witnesses, bounds, and reproducible optimality proofs</a>.

Siddhartha Mahajan, <a href="/A398723/a398723.svg">Illustrations of the proved optima for n = 1..25</a>
```

## FORMULA

```text
For n >= 14, a(n) <= floor((4*n^2 + 5*n - d(n mod 8))/8), where (d(0),...,d(7)) = (26,23,18,23,20,23,26,11).

a(n) <= A055397(n) (The unconstrained still life problem)
```

## EXAMPLE

```text
a(2) = 4, realized by the 2 X 2 block.
```

## MAPLE

None entered.

## MATHEMATICA

None entered.

## PROG

None entered.

## CROSSREFS

```text
Cf. A055397.
```

## KEYWORD

```text
nonn,hard,more
```

The site may display automatic workflow keywords such as `allocated` and
`changed`; they are not part of the manually entered keyword line above.

## AUTHOR

```text
Siddhartha Mahajan, Sep 05 2026
```

## Recommended next edit

The only substantive edit currently needed is to remove the ambiguous term
"8-connected". A concise replacement is:

```text
NAME
Maximum population of a still life contained in an n X n square in Conway's Game of Life, with a dead exterior, whose live cells are connected by king moves.
```

Then replace the first comment with:

```text
This is A055397 with the additional constraint that the graph of live cells, with two cells adjacent when they share an edge or a corner, is connected. Thus a chess king can move between any two live cells through live cells. Births immediately outside the square are forbidden. By convention, a(1) = 0 for the empty board.
```

Minor copy edits, if making another revision:

- End the illustration link with a period.
- Change the second formula line to `a(n) <= A055397(n), the unrestricted
  still-life maximum.`
- Leave the single CAISc link in place; the duplicate seen in edit #11 is not
  present in the combined proposed entry.
- The upper-bound and lower-bound construction details can remain in the
  repository unless an editor asks for more. They are not required to answer
  the terminology question.

## Complete all-n solution update (December 2026)

Every term of `A398723` is now proved unconditionally:

- **Exact terms `n = 1..50`** (`data/exact_prefix.txt`):
  `0, 4, 6, 8, 11, 18, 28, 32, 43, 53, 63, 76, 88, 102, 119, 134, 151, 170, 188, 210, 230, 251, 276, 299, 325, 351, 377, 406, 435, 465, 497, 528, 562, 596, 631, 668, 704, 742, 782, 821, 863, 906, 948, 993, 1037, 1083, 1131, 1178, 1228, 1279`
- **FORMULA (exact for all `n >= 35`, sharp at `a(34) = 596 < 597`)**:
  `For n >= 35, a(n) = floor((4*n^2 + 5*n - d(n mod 8))/8), where (d(0),...,d(7)) = (26, 23, 18, 23, 20, 23, 26, 19); hence a(n) = a(n-8) + 8*n - 27 for n >= 43.`
- **PROG (Python)**:
  ```python
  INIT = (0, 4, 6, 8, 11, 18, 28, 32, 43, 53, 63, 76, 88, 102, 119, 134, 151,
          170, 188, 210, 230, 251, 276, 299, 325, 351, 377, 406, 435, 465, 497,
          528, 562, 596)
  D = (26, 23, 18, 23, 20, 23, 26, 19)
  def A398723(n): return INIT[n - 1] if n <= 34 else (4*n*n + 5*n - D[n & 7]) >> 3
  ```
