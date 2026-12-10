import pytest

from internal.models.roletype import ROLE_TYPE_CODE_TO_ENUM, RoleTypeCode, RoleTypeEnum
from internal.models.status import STATUS_CODE_TO_ENUM, StatusCode, StatusEnum


@pytest.mark.parametrize(
    ("mapping", "code_enum", "name_enum"),
    [
        (STATUS_CODE_TO_ENUM, StatusCode, StatusEnum),
        (ROLE_TYPE_CODE_TO_ENUM, RoleTypeCode, RoleTypeEnum),
    ],
    ids=["status", "roletype"],
)
def test_mapping_covers_every_code_exactly_once(mapping, code_enum, name_enum):
    assert set(mapping) == set(code_enum)
    assert sorted(mapping.values()) == sorted(name_enum)


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (1, StatusEnum.APPLIED),
        (2, StatusEnum.INTERVIEWING),
        (3, StatusEnum.SELECTED),
        (4, StatusEnum.REJECTED),
    ],
)
def test_status_code_mapping(code, expected):
    assert STATUS_CODE_TO_ENUM[StatusCode(code)] is expected


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (1, RoleTypeEnum.PART_TIME),
        (2, RoleTypeEnum.FULL_TIME),
        (3, RoleTypeEnum.CONTRACT),
        (4, RoleTypeEnum.INTERNSHIP),
    ],
)
def test_roletype_code_mapping(code, expected):
    assert ROLE_TYPE_CODE_TO_ENUM[RoleTypeCode(code)] is expected
