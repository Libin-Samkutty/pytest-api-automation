# Migration Note — Robot Framework → Pytest

`tests/integration/test_migrated_robot_cases.py` in this repo is a small,
labeled subset showing how an ordered Robot Framework API suite gets ported
to pytest — not by translating syntax line-for-line, but by removing a
structural ordering dependency that doesn't survive tag filtering, retries,
or parallel/random execution order.

## The anti-pattern being retired

RF suites of this shape use **ordered `*** Test Cases ***` entries stitched
together with a Suite Variable** — one case creates an entity and stashes its
id in a suite-scoped variable, later cases read that variable to update or
delete it. This works fine under a single linear run, but breaks under any
of:

- a case being skipped, retried, or run with `--include`/`--exclude` tags
- parallel or randomized test-order execution (e.g. pabot `--testlevelsplit`,
  or pytest-xdist)
- an earlier case in the file failing and aborting the suite before later
  cases run

The porting work isn't just a syntax translation — it's **removing the
ordering dependency** by making each scenario self-contained: create → act →
clean up, all inside one test function, with nothing shared across tests
except read-only fixtures (`DataFactory`, the DummyJSON client).

## Before (Robot Framework)

```robotframework
*** Settings ***
Library    RequestsLibrary
Resource   ../resources/common_resources.robot
Suite Setup    Create Session    api    ${BASE_URL}

*** Variables ***
${PRODUCT_ID}    ${EMPTY}

*** Test Cases ***
Create Product
    [Tags]    smoke
    ${response}=    POST On Session    api    /products/add    json=${VALID_PRODUCT}
    Status Should Be    201    ${response}
    Set Suite Variable    ${PRODUCT_ID}    ${response.json()}[id]

Update Product
    [Tags]    smoke
    # depends on Create Product having already run and set ${PRODUCT_ID} -
    # `robot --exclude smoke` or reordering the file breaks this silently
    ${response}=    PUT On Session    api    /products/${PRODUCT_ID}    json=&{UPDATE_PAYLOAD}
    Status Should Be    200    ${response}

Delete Product
    [Tags]    smoke
    ${response}=    DELETE On Session    api    /products/${PRODUCT_ID}
    Status Should Be    200    ${response}
```

## After (pytest — `tests/integration/test_migrated_robot_cases.py`)

```python
class TestProductLifecycleMigratedFromRobot:
    @pytest.mark.mocked
    def test_create_update_and_delete_product_is_self_contained(self, mocked_dummyjson_client):
        product = DataFactory.create_product()
        create_response = mocked_dummyjson_client.add_product(product)
        assert_status(create_response, 201)
        product_id = create_response.json()["id"]

        update_response = mocked_dummyjson_client.update_product(
            product_id, {"title": "Migrated Title"}
        )
        assert_status(update_response, 200)

        delete_response = mocked_dummyjson_client.delete_product(product_id)
        assert_status(delete_response, 200)
```

Every id needed by a later step is a **local variable inside the test**, not
suite-scoped state. `pytest -k test_can_run_in_isolation` (the companion case
in the same file) proves the point directly: it runs the same lifecycle
standalone, in any order, with no prior test required.

## Verifying zero divergence during a real migration

The way to verify a port like this hasn't changed behavior is to run the old
and new suites **side by side** against the same build for a full release
cycle, diffing pass/fail outcomes case-by-case, build over build. Divergence
shows up as one suite passing where the other fails. Only once a full cycle
shows no divergence is it safe to retire the old suite — a single green run
isn't enough confidence on its own.
