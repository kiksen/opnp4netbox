from opnp4nb import constants as C
from opnp4nb.models.pnp_models import FlowRun

runs = FlowRun.from_template(C.Flow.DAY0)


# while True:
#     print(runs.current)

#     pass

for i in range(1, 5):
    print("----------------------------------")
    if runs.current.status == C.FlowStatus.RUNNING:
        runs.finish_current()
    runs.start_next()

    for e in runs.entries:
        print(f"{e.work} -> {e.status}")
