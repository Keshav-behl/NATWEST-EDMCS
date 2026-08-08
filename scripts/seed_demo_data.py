"""Seeds a demo "Cost Center" dimension with a primary organizational hierarchy
and a second, alternate hierarchy set that regroups the same leaf cost centers
by regulatory reporting category instead of org structure.

Run directly against DATABASE_URL:
    .venv/bin/python -m scripts.seed_demo_data
"""

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.application import Application
from app.models.dimension import Dimension
from app.models.hierarchy_edge import HierarchyEdge
from app.models.hierarchy_set import HierarchySet
from app.models.node import Node
from app.models.node_property_value import NodePropertyValue
from app.models.node_type import NodeType
from app.models.property import Property

DEMO_APPLICATION_NAME = "GOV-CHAIN Demo Bank"


def seed(db: Session) -> dict:
    application = Application(
        name=DEMO_APPLICATION_NAME, description="Demo chart-of-accounts bank"
    )
    db.add(application)
    db.flush()

    dimension = Dimension(application_id=application.id, name="Cost Center")
    db.add(dimension)
    db.flush()

    node_type = NodeType(dimension_id=dimension.id, name="Cost Center")
    db.add(node_type)
    db.flush()

    name_prop = Property(
        node_type_id=node_type.id, name="name", data_type="string", required=True
    )
    code_prop = Property(
        node_type_id=node_type.id,
        name="code",
        data_type="string",
        unique_in_dimension=True,
    )
    db.add_all([name_prop, code_prop])
    db.flush()

    org_hierarchy = HierarchySet(
        dimension_id=dimension.id,
        name="Org Structure",
        parent_node_type_id=node_type.id,
        child_node_type_id=node_type.id,
    )
    regulatory_hierarchy = HierarchySet(
        dimension_id=dimension.id,
        name="Regulatory Reporting",
        parent_node_type_id=node_type.id,
        child_node_type_id=node_type.id,
    )
    db.add_all([org_hierarchy, regulatory_hierarchy])
    db.flush()

    def make_node(name: str, code: str | None = None) -> Node:
        node = Node(node_type_id=node_type.id)
        db.add(node)
        db.flush()
        db.add(NodePropertyValue(node_id=node.id, property_id=name_prop.id, value=name))
        if code is not None:
            db.add(NodePropertyValue(node_id=node.id, property_id=code_prop.id, value=code))
        db.flush()
        return node

    def link(hierarchy_set: HierarchySet, parent: Node, child: Node) -> None:
        db.add(
            HierarchyEdge(
                hierarchy_set_id=hierarchy_set.id,
                parent_node_id=parent.id,
                child_node_id=child.id,
            )
        )

    natwest_group = make_node("NatWest Group")
    retail_banking = make_node("Retail Banking")
    technology = make_node("Technology")
    corporate_functions = make_node("Corporate Functions")

    cc_1001 = make_node("Branch Ops North", code="1001")
    cc_1002 = make_node("Branch Ops South", code="1002")
    cc_2001 = make_node("Software Engineering", code="2001")
    cc_2002 = make_node("Data & Platform Engineering", code="2002")
    cc_3001 = make_node("Finance", code="3001")

    for parent, child in [
        (natwest_group, retail_banking),
        (natwest_group, technology),
        (natwest_group, corporate_functions),
        (retail_banking, cc_1001),
        (retail_banking, cc_1002),
        (technology, cc_2001),
        (technology, cc_2002),
        (corporate_functions, cc_3001),
    ]:
        link(org_hierarchy, parent, child)

    regulatory_reporting_root = make_node("Regulatory Reporting")
    retail_regulatory_category = make_node("Retail Regulatory Category")
    technology_regulatory_category = make_node("Technology Regulatory Category")

    for parent, child in [
        (regulatory_reporting_root, retail_regulatory_category),
        (regulatory_reporting_root, technology_regulatory_category),
        (retail_regulatory_category, cc_1001),
        (retail_regulatory_category, cc_1002),
        (technology_regulatory_category, cc_2001),
        (technology_regulatory_category, cc_2002),
    ]:
        link(regulatory_hierarchy, parent, child)

    db.flush()

    return {
        "application_id": application.id,
        "dimension_id": dimension.id,
        "node_type_id": node_type.id,
        "org_hierarchy_set_id": org_hierarchy.id,
        "regulatory_hierarchy_set_id": regulatory_hierarchy.id,
        "natwest_group_id": natwest_group.id,
        "regulatory_reporting_root_id": regulatory_reporting_root.id,
        "cc_1001_id": cc_1001.id,
        "cc_1002_id": cc_1002.id,
        "cc_2001_id": cc_2001.id,
        "cc_2002_id": cc_2002.id,
        "cc_3001_id": cc_3001.id,
    }


def main() -> None:
    db = SessionLocal()
    try:
        existing = (
            db.query(Application).filter(Application.name == DEMO_APPLICATION_NAME).first()
        )
        if existing is not None:
            print(f"Demo data already seeded ('{DEMO_APPLICATION_NAME}' exists) — skipping.")
            return
        ids = seed(db)
        db.commit()
        print(f"Seeded demo data: {ids}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
