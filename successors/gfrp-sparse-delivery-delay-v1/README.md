# GFRP evidence deadlines with a limited number of slow returns

The [fixed-delay study](../gfrp-certificate-deadline-v1/README.md)
applies one delay to every attempted image. Here most attempts
produce their flags immediately. At most one or two flags
arrive after a common delay L. A flag can report either success
or loss, and both outcomes can be slow. The two budgets are
independent. An unattempted ordinal consumes neither budget.

The scenario list fixes a repeat and two hidden masks across
the eight ordinals. Any realized sequence allowed by the attempt
budgets extends to one of these scenarios by assigning fast
success to unused ordinals. A policy observes each prior attempt
as pending, returned success or returned loss. Observation
classes partition the surviving possibilities before each
decision. A minimax recursion chooses whether to attempt or skip
and minimizes the largest attempt count.

At the evidence deadline, a mask can use successful fast
attempts plus successful slow attempts whose delays have elapsed.
The exact delay classes come from pairwise cycle gaps on the
two archives. The terminal readiness classes use elapsed cycles
from each acquisition to the eighth opportunity. Both clocks
count equality. The maximum remaining delay feasible at the
eventual minimum budget gives the waiting allowance for that
class. If the threshold is unbounded, the policy can certify
without using any slow image by that deadline.

The independent audit reconstructs the rate predicate from
the inherited producer evidence and checks fixed schedules,
Boolean budget feasibility, deadline boundaries and literal
observable histories. Run run_sparse_delay.py with seal, then
capture with the printed freeze digest. Replay and audit take
the freeze and study digests.
