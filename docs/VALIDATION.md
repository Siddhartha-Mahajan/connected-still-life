# Validation scope

The release contains 49 nonempty ledger witnesses (`n=2..50`), 12 finite bridge
witnesses (`n=51..60,63,65`), 16 certified period-16 macrotile generator families,
and complete upper- and lower-bound evidence determining C(n) for every positive
integer n ≥ 1 (all 50 values n=1,...,50 explicitly, and C(n)=U(n) for all n≥35).

The routine audit verifies both board implementations, bounds arithmetic,
complete candidate disconnection for n=5 and n=8, row-result/source consistency,
the finite closure summaries, n=22 dependency hashes and terminal endpoint
contradiction, independent terminal recomputations for n=26,27,28,34, the
residue-7 depth-6 upper certificate, the 16-family period-16 generator
certificate, proof-index coverage and every distributed checksum.

The small-proof replay regenerates all 16 block-free threshold boards at n=5
and all 24 at n=8, and the entire n=10 and n=11 row computations. The n=13
certificate represents 3,926,925,326 transitions and optimum 88. Its source
and full regeneration command are included, as is an independent small-width
transition audit.

The finite n=19 and n=22 proofs retain all necessary boundary layers, not only
their terminal contradictions. The large proof generators were checked against
their complete records. Moving files and changing JSON whitespace requires
updated dependency hashes, not a change to the enumerated mathematical states.
Use the explicit full replay commands when independently verifying completeness;
the quick audit does not regenerate those states.

All 12 regression tests pass. The tests cover the exterior ring, diagonal connectivity, exact cycle-join
equivalence on random and adversarial graphs, complete small-board threshold
enumeration, and deliberate certificate corruption. A copied release can be
tested without the surrounding research project. The isolated-directory audit
and complete small-proof replay also pass. The reorganized n=22 drivers
regenerated depths 5–8, including complete accelerated record equality at depth
eight, and the n=19 exclusion regenerated completely. The full n=22 chain
remains included for independent regeneration through depth eleven.

No solver success summary substitutes for a proof in this release. The trust
boundary remains the mathematical completeness and correct implementation of
the row and boundary enumerators, plus the cited unrestricted maxima. No
proof-assistant formalization is claimed.
