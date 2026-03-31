"""
Entities for the Hampton, VA tax and fee system.
"""

from openfisca_core.entities import build_entity

Household = build_entity(
    key="household",
    plural="households",
    label="A Hampton household / residential unit",
    roles=[
        {
            "key": "member",
            "plural": "members",
            "label": "Member of household",
        },
    ],
    doc="""
    A Hampton City household for purposes of utility fee and property tax simulation.
    """,
)

Person = build_entity(
    key="person",
    plural="persons",
    label="A person in Hampton",
    is_person=True,
    doc="A person residing in Hampton, VA.",
)

entities = [Person, Household]
