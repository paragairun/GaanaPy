import re

import pytest

from app import SEARCH_QUERY_PATTERN


@pytest.mark.parametrize(
    "query",
    [
        "yeh kaun chitrakar hai mukesh, satish bhatia",
        'kesariya (from "brahmastra") pritam, arijit singh',
        "ae mere pyare watan - manna dey",
        "rock & roll",
        "कभी कभी",
    ],
)
def test_search_query_accepts_titles_artists_and_punctuation(query):
    assert re.fullmatch(SEARCH_QUERY_PATTERN, query)


@pytest.mark.parametrize("query", ["", "song\nname", "song\x00name", "song\x7fname"])
def test_search_query_rejects_empty_or_control_characters(query):
    assert not re.fullmatch(SEARCH_QUERY_PATTERN, query)
