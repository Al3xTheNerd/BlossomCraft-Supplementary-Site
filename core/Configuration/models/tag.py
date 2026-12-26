from core.extensions import db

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
