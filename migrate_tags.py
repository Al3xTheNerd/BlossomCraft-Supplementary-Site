from core import app, config
from core.extensions import db
from core.Configuration.models.tag import Tag
from core.ItemListing.models.item import Item

with app.app_context():
    db.create_all()

    # 1. Seed tags from config.tags
    tag_map = {}
    for category, tag_list in config.tags.items():
        for tag_name in tag_list:
            if tag_name not in tag_map:
                existing = Tag.query.filter_by(name=tag_name).first()
                if not existing:
                    existing = Tag(name=tag_name, category=category, scope="both")
                    db.session.add(existing)
                    db.session.flush()
                tag_map[tag_name] = existing

    # 2. Backfill existing Item.TagPrimary..TagSeptenary into item_tags
    for item in Item.query.all():
        legacy_tags = [
            item.TagPrimary, item.TagSecondary, item.TagTertiary,
            item.TagQuaternary, item.TagQuinary, item.TagSenary, item.TagSeptenary
        ]
        for t_name in legacy_tags:
            if t_name and t_name.strip():
                t_name = t_name.strip()
                if t_name not in tag_map:
                    new_tag = Tag(name=t_name, category="Miscellaneous", scope="both")
                    db.session.add(new_tag)
                    db.session.flush()
                    tag_map[t_name] = new_tag
                if tag_map[t_name] not in item.tags:
                    item.tags.append(tag_map[t_name])

    db.session.commit()
    print(f"Done! Seeded {len(tag_map)} tags and linked existing items.")
