from flask import render_template, request, flash, redirect, url_for
from sqlalchemy import or_, func
from core.Configuration.models.tag import Tag, item_tags
from collections import Counter
from json import loads
from typing import List

from core.ItemListing import bp
from core.ItemListing.models import Item, Crate
from core.ItemListing.models import Set as ItemSets
from core.ItemListing.utils import getTermFilters, TagCols, SingleTagQuery, noDupes, currentCrateData
from core.MiscellaneousItemList.models import MiscellaneousItem, MiscellaneousGroup

from core.MiscellaneousItemList.models import MiscellaneousGroup
from core.config import server_rarity_list


import core.config as c


@bp.route("/", methods = ["GET", "POST"])
def Index():
    items = None
    if request.method == 'POST':
        search = request.form['search']
        if not search: 
            flash("Try entering a query!")
        conditions = []
        
        conditions += getTermFilters(search, Item) # type: ignore
            
        items = Item.query.where(*conditions).order_by(Item.ItemOrder).all()
        if not items:
            items = None
            flash("No results found!")
    if items:
        items = noDupes(items)  
    return render_template("ItemListing/public/index.html", Items=items)


@bp.route('/all')
@bp.route('/all/<int:page>/')
@bp.route('/all/<int:page>/<int:quantity>')
def AllItems(page: int=1, quantity:int=25):
    pagination = Item.query.order_by(Item.ItemOrder).paginate(page=page, per_page=quantity, error_out=False)
    return render_template("ItemListing/public/allitems.html", Items = pagination.items, pagination = pagination)


@bp.route('/item/<itemID>')
def SingleItem(itemID):
    item: Item | None = Item.query.filter_by(id = itemID).one_or_none()
    if item:
        PrimaryCrate: Crate | None = Crate.query.filter_by(id = item.CrateID).first()
        PrimaryConnectedGroup = MiscellaneousGroup.query.filter_by(id = item.ConnectedItems).one_or_none()
        if PrimaryCrate:
            item.CrateName = PrimaryCrate.CrateName
    else:
        item = Item()
        item.ItemHTML = "<div class='mc-gold'>This is not a valid item id. Try again, or don't, it's not actually my problem.</div>"
        item.id = 0
        PrimaryCrate = None
        PrimaryConnectedGroup = None
    return render_template("ItemListing/public/singleItem.html", PrimaryItem = item, PrimaryGroup = PrimaryConnectedGroup)

@bp.route('/rawitem/<itemID>')
def SingleItemRaw(itemID):
    item = Item.query.filter_by(id = itemID).first()
    if item:
        return render_template("ItemListing/public/singleItemRaw.html", item = item)
    else:
        flash("Item not found.")
        return redirect(url_for("all"))



@bp.route('/crate/<crateTag>')
def SingleCrate(crateTag):
    crate: Crate | None = Crate.query.filter_by(URLTag = crateTag).first()
    if crate:
        items = Item.query.filter_by(CrateID = crate.id).order_by(Item.ItemOrder).all()
        return render_template("ItemListing/public/genericDisplay.html", Items = items, Crate = crate)
    else:
        flash("Crate not found.")
        return redirect(url_for("ItemListing.AllCrates"))
    

@bp.route('/crates')
def AllCrates():
    crates: List[Crate] = Crate.query.all()
    crateList = {
        "Seasonal" : [],
        "Side" : [],
        "Misc" : [],
        "" : []
        }
    for crate in crates:
        crateList[crate.CrateType].append(crate)
    for key in list(crateList.keys()):
        if len(crateList[key]) == 0:
            del crateList[key]
    return render_template("ItemListing/public/allCrates.html", SortedCrates = crateList)


@bp.route('/tags')
def AllTags():
    all_tags = Tag.query.order_by(func.lower(Tag.category), func.lower(Tag.name)).all()
    grouped_tags = {}
    stats = Counter()
    tag_colors = {}

    for t in all_tags:
        cat = t.category or "Miscellaneous"
        grouped_tags.setdefault(cat, []).append(t.name)
        stats[t.name] = len(t.items) + len(t.misc_items)
        tag_colors[t.name] = t.color or "#6c757d"

    return render_template(
        "ItemListing/public/allTags.html",
        stats=stats,
        tags=grouped_tags,
        tag_colors=tag_colors,
    )


@bp.route('/tag/<cat>/<tag>')
def SingleTag(cat, tag):
    items = []
    misc_items = []

    if tag == "all":
        cat_tags = Tag.query.filter(func.lower(Tag.category) == cat.lower()).all()
        seen_ids = set()
        seen_misc_ids = set()
        for t in cat_tags:
            for item in t.items:
                if item.id not in seen_ids:
                    items.append(item)
                    seen_ids.add(item.id)
            for m_item in t.misc_items:
                if m_item.id not in seen_misc_ids:
                    misc_items.append(m_item)
                    seen_misc_ids.add(m_item.id)

        if not items and cat in c.tags:
            items = Item.query.filter(
                or_(
                    or_(Item.TagPrimary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagSecondary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagTertiary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagQuaternary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagQuinary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagSenary == x for x in c.tags[cat]),  # type: ignore
                    or_(Item.TagSeptenary == x for x in c.tags[cat]),  # type: ignore
                )
            ).order_by(Item.ItemOrder).all()
        items.sort(key=lambda x: x.ItemOrder or 0)
        misc_items.sort(key=lambda x: x.ItemOrder or 0)
    else:
        db_tag = Tag.query.filter(func.lower(Tag.name) == tag.lower()).first()
        if db_tag:
            if db_tag.items:
                items = sorted(db_tag.items, key=lambda x: x.ItemOrder or 0)
            if db_tag.misc_items:
                misc_items = sorted(db_tag.misc_items, key=lambda x: x.ItemOrder or 0)
        if not items and not misc_items:
            items = SingleTagQuery(tag)  # type: ignore

    return render_template(
        "ItemListing/public/genericDisplay.html",
        Items=noDupes(items) if tag != "Repeat Appearance" else items,
        MiscItems=misc_items,
        Category=cat,
        Tag=tag,
    )


@bp.route('/sets')
def AllSets():
    sets: List[ItemSets] = ItemSets.query.all()
    sortedSets = {"" : []}
    for setType in c.validSetTypes:
        sortedSets[setType] = []
    for set in sets:
        sortedSets[set.Type].append(set)
    return render_template("ItemListing/public/allSets.html", sets = sortedSets)

@bp.route('/set/<setID>')
def SingleSet(setID):
    set: ItemSets | None = ItemSets.query.filter(ItemSets.id == setID).first()
    if not set:
        flash("That set does not exist. Try again some other day.")
        return redirect('/sets')
    items: List[Item] = Item.query.filter(Item.id.in_(loads(set.ItemList))).all()
    return render_template("ItemListing/public/singleSet.html", Items = items, set = set)


@bp.route('/stats')
def Stats():
    stats = Counter()

    db_tags = Tag.query.order_by(func.lower(Tag.name)).all()
    if db_tags:
        for t in db_tags:
            stats[t.name] = len(t.items)
    else:
        rows = Item.query.with_entities(
            Item.TagPrimary,
            Item.TagSecondary,
            Item.TagTertiary,
            Item.TagQuaternary,
            Item.TagQuinary,
            Item.TagSenary,
            Item.TagSeptenary,
        ).all()
        for row in rows:
            for tag in row:
                if tag:
                    stats[tag] += 1

    stats["Crate"] = Crate.query.count()

    misc_stats = Counter()
    misc_db_tags = Tag.query.filter(Tag.scope.in_(["both", "misc"])).order_by(func.lower(Tag.name)).all()
    for t in misc_db_tags:
        if t.misc_items:
            misc_stats[t.name] = len(t.misc_items)

    misc_groups = MiscellaneousGroup.query.count()
    misc_total = MiscellaneousItem.query.count()
    crate_total = Item.query.count()

    return render_template(
        "ItemListing/public/stats.html",
        stats=stats,
        total=crate_total,
        misc_stats=misc_stats,
        misc_total=misc_total,
        misc_groups=misc_groups,
        grand_total=crate_total + misc_total,
    )


@bp.route('/search', methods=['GET', 'POST'])  # type: ignore
def Search():
    formattedCrates = currentCrateData()
    rarityList = server_rarity_list
    items = []
    recentTerm, recentCrate, recentTag, recentTagTwo, recentTagThree, recentRarity = ("", "", "", "", "", "")
    selected_tags = []
    if request.method == 'POST':
        form = request.form.to_dict()
        conditions = []
        if form["Term"]:
            recentTerm = form["Term"]
            conditions += getTermFilters(recentTerm, Item)
        if form["Crate"]:
            recentCrate = form["Crate"]
            conditions.append(Item.CrateID == int(form["Crate"]))
        for field_name, target in (("Tag", "recentTag"), ("TagTwo", "recentTagTwo"), ("TagThree", "recentTagThree")):
            val = form.get(field_name, "").strip()
            if val:
                if target == "recentTag":
                    recentTag = val
                elif target == "recentTagTwo":
                    recentTagTwo = val
                else:
                    recentTagThree = val
                selected_tags.append(val)
        if form["Rarity"]:
            recentRarity = form["Rarity"]
            rarity = ""
            if form["Rarity"] in rarityList:
                rarity = form["Rarity"]
                conditions.append(Item.RarityHuman.ilike(f"%{rarity}%"))
            if form["Rarity"] == "0":
                conditions.append(Item.RarityHuman.is_(""))

        query = Item.query.where(*conditions)
        for tag_name in selected_tags:
            tag_exists = (
                Item.query
                .join(item_tags, Item.id == item_tags.c.item_id)
                .join(Tag, Tag.id == item_tags.c.tag_id)
                .filter(func.lower(Tag.name) == tag_name.lower())
                .limit(1)
                .first()
            )
            if tag_exists:
                query = query.filter(
                    Item.tags.any(func.lower(Tag.name) == tag_name.lower())
                )
            else:
                query = query.filter(or_(col.ilike(tag_name) for col in TagCols))  # type: ignore

        items = query.order_by(Item.ItemOrder).all()

        if len(items) == 0:
            flash("No Results Found!", "dark")

    db_tag_names = [t.name for t in
                    Tag.query.filter(Tag.scope.in_(["both", "crate"])).order_by(func.lower(Tag.name)).all()]
    return render_template("ItemListing/public/search.html",
                           validTags=db_tag_names or c.validTags,
                           currentCrates=formattedCrates,
                           rarityList=rarityList,
                           Items=items,
                           recentTerm=recentTerm,
                           recentTag=recentTag,
                           recentTagTwo=recentTagTwo,
                           recentTagThree=recentTagThree,
                           recentCrate=recentCrate,
                           recentRarity=recentRarity,
                           numResults=len(items))
