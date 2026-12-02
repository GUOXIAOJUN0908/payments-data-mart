import json

import duckdb
import pytest
from dbt.cli.main import dbtRunner

import generate_sources
from run import DBT_ARGS


@pytest.fixture(scope="session")
def built():
    out = generate_sources.generate()
    generate_sources.write(out)
    result = dbtRunner().invoke(["build", *DBT_ARGS])
    con = duckdb.connect(str(generate_sources.DB))
    yield {"dbt": result, "truth": out["truth"], "con": con, "q": lambda s: con.execute(s).df()}
    con.close()
