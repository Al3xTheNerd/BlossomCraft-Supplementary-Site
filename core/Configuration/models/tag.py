from core.extensions import db
from sqlalchemy import func

item_tags = db.Table(
    'item_tags',
    db.Column('item_id', db.Integer, db.ForeignKey('item.id', ondelete='CASCADE'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id', ondelete='CASCADE'), primary_key=True)
)

misc_item_tags = db.Table(
    'misc_item_tags',
    db.Column('misc_item_id', db.Integer, db.ForeignKey('miscellaneous_item.id', ondelete='CASCADE'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id', ondelete='CASCADE'), primary_key=True)
)


class Tag(db.Model):
    """Dynamic Tag shared across Main Crates and Miscellaneous Items."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)
    category = db.Column(db.String(64), nullable=False, default="Miscellaneous")
    color = db.Column(db.String(16), nullable=True, default="#6c757d")
    scope = db.Column(db.String(16), nullable=False, default="both")  # "both", "crate", or "misc"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "color": self.color,
            "scope": self.scope,
        }


def sync_entity_tags(entity, raw_tags, default_category="Miscellaneous", default_color="#6c757d", scope="both"):
    """Dual-sync dynamic Tag rows/relationships and legacy TagPrimary..TagSeptenary."""
    names = []
    seen = set()
    for t in (raw_tags or []):
        if not t:
            continue
        name = (t.name if hasattr(t, "name") else str(t)).strip()
        key = name.lower()
        if name and key not in seen:
            seen.add(key)
            names.append(name)

    tag_objs = []
    for name in names:
        tag_obj = Tag.query.filter(func.lower(Tag.name) == name.lower()).first()
        if not tag_obj:
            tag_obj = Tag(
                name=name,
                category=default_category,
                color=default_color,
                scope=scope,
            )
            db.session.add(tag_obj)
            db.session.flush()
        tag_objs.append(tag_obj)

    if hasattr(entity, "tags"):
        entity.tags = tag_objs

    legacy_cols = [
        "TagPrimary", "TagSecondary", "TagTertiary",
        "TagQuaternary", "TagQuinary", "TagSenary", "TagSeptenary",
    ]
    for idx, attr in enumerate(legacy_cols):
        if hasattr(entity, attr):
            setattr(entity, attr, names[idx] if idx < len(names) else None)

    return tag_objs
