"""Tree → Text's records and enums (lift): a text as the reader writes a tree with records, lifted."""

from base_node_blender import parse, to_source
from base_node_blender.lift import lift
from base_node_blender.records import interface, lower

TYPES = [
    "record Timer(left: Float = 0.0, duration: Float = 1.0 in 0.0..)",
    "record Box(min: Vector, max: Vector)",
    "enum Easing(Linear, Smooth, In, Out)",
    "enum Command(Spawn(at: Vector), Quit)",
    "record Enemy(hp: Int = 3)",
]


def kept(inputs=None, outputs=None, every=None):
    return {"types": TYPES, "INPUT": inputs or {}, "OUTPUT": outputs or {},
            "outputs": every if every is not None else list(outputs or {})}


def lifted(text, graphs, callees=None, brought=()):
    """The text, its graphs given what their trees kept (by name), lifted."""
    file = parse(text)
    lift(file, {id(g): graphs[g.name] for g in file.graphs if g.name in graphs}, callees or {}, brought)
    return to_source(file)


TIMER = kept({"timer": {"type": "Timer"}}, {"timer": {"type": "Timer"}}, ["timer", "done"])


def test_separate_and_store_are_fields_and_with():
    text = lifted("""geometry graph timer(timer: Bundle, dt: Float, start: Bool) -> (timer: Bundle, done: Bool) {
  separate_bundle = SeparateBundle(timer) -> (left: Float, duration: Float)
  next = max(separate_bundle.left - dt, 0.0)
  return (
    timer: StoreBundleItem(bundle: timer, path: "left", item: start ? separate_bundle.duration : next),
    done: not start and separate_bundle.left > 0.0 and next <= 0.0)
}
""", {"timer": TIMER})
    assert "record Timer(left: Float = 0.0, duration: Float = 1.0 in 0.0..)\n\n" in text
    assert "record Box" not in text and "enum" not in text  # only the types the text writes
    assert "graph timer(timer: Timer, dt: Float, start: Bool) -> (timer: Timer, done: Bool)" in text
    assert "next = max(timer.left - dt, 0.0)" in text
    assert "timer: timer with (left: start ? timer.duration : next)" in text
    assert "SeparateBundle" not in text and "separate_bundle" not in text


def test_chained_stores_are_one_with_and_one_output_named_as_its_type_is_single():
    text = lifted("""geometry graph press(button: Bundle, now: Bool) -> (Button: Bundle) {
  return (
    Button: StoreBundleItem[BOOLEAN](
      bundle: StoreBundleItem[BOOLEAN](bundle: button, path: "now", item: now),
      path: "before",
      item: (SeparateBundle(button) -> (now: Bool, before: Bool)).now))
}
""", {"press": {"types": ["record Button(now: Bool, before: Bool = false)"],
                "INPUT": {"button": {"type": "Button"}}, "OUTPUT": {"Button": {"type": "Button"}},
                "outputs": ["Button"]}})
    assert "graph press(button: Button, now: Bool) -> Button {" in text
    assert "return button with (now: now, before: button.now)" in text


def test_a_store_of_another_type_stays():
    text = lifted("""geometry graph g(timer: Bundle) -> (timer: Bundle) {
  return (timer: StoreBundleItem[INT](bundle: timer, path: "left", item: 1))
}
""", {"g": TIMER})
    assert "StoreBundleItem[INT](bundle: timer" in text


def test_enum_input_and_match_and_record_default():
    text = lifted("""geometry graph ease(easing: Int(description: "Easing: 0 Linear, 1 Smooth, 2 In, 3 Out") = 1 in 0..3,
    t: Float, area: Bundle) -> Float {
  return IndexSwitch(easing, t, t * t, t * t, 0.0)
}
""", {"ease": kept({"easing": {"type": "Easing"}, "area": {"type": "Box", "default": "Box(max: (1.0, 1.0, 1.0))"}})})
    assert "easing: Easing = Easing.Smooth,\n" in text and "area: Box = Box(max: (1.0, 1.0, 1.0))\n" in text
    # A value two cases share is the other cases'
    assert "match easing { Linear: t, Out: 0.0, _: t * t }" in text


def test_a_description_of_its_own_and_a_switch_of_other_items_stay():
    text = lifted("""geometry graph g(e: Int(description: "How to ease") in 0..3) -> Float {
  return IndexSwitch(e, 1.0, 2.0)
}
""", {"g": kept({"e": {"type": "Easing"}})})
    assert 'g(e: Easing(description: "How to ease")) -> Float' in text
    assert "IndexSwitch(e, 1.0, 2.0)" in text


def test_combine_bundles_and_calls():
    callee = kept({"area": {"type": "Box", "default": "Box(min: (0.0, 0.0, 0.0), max: (1.0, 1.0, 1.0))"},
                   "easing": {"type": "Easing"}, "c": {"type": "Command"}})
    text = lifted("""geometry graph user(b: Bundle) -> Float {
  t = CombineBundle(left: 0.5, duration: 1.0)
  w = wrap(position: (1.0, 2.0, 3.0), area: CombineBundle(min: (0.0, 0.0, 0.0), max: (1.0, 1.0, 1.0)))
  w2 = wrap(position: (1.0, 2.0, 3.0), area: b, easing: 2)
  s = wrap(c: CombineBundle(case: 0, at: (1.0, 2.0, 3.0)))
  q = wrap(c: CombineBundle(case: 1))
  return w.x + w2.y
}
""", {"user": kept({"b": {"type": "Box"}})}, {"wrap": callee}, brought={"Box"})
    assert "record Box" not in text  # brought by a use
    assert "record Timer" in text and "enum Easing" in text and "enum Command" in text
    assert "t = Timer(left: 0.5)" in text
    assert "w = wrap(position: (1.0, 2.0, 3.0))\n" in text  # the default the call built
    assert "w2 = wrap(position: (1.0, 2.0, 3.0), area: b, easing: Easing.In)" in text
    assert "s = wrap(c: Command::Spawn(at: (1.0, 2.0, 3.0)))" in text
    assert "q = wrap(c: Command.Quit)" in text


def test_a_bundle_by_hand_stays():
    text = lifted("""geometry graph g() -> Float {
  b = CombineBundle(width: 2.0)
  return SeparateBundle(b) -> (width: Float)
}
""", {"g": kept()})
    assert "CombineBundle(width: 2.0)" in text and "SeparateBundle(b)" in text and "record" not in text


def test_a_record_of_a_value_that_is_no_name():
    callee = kept(outputs={"timer": {"type": "Timer"}}, every=["timer", "done"])
    text = lifted("""geometry graph g(t: Bundle) -> Float {
  separate_bundle = SeparateBundle(f(timer: t).timer) -> (left: Float, duration: Float)
  return separate_bundle.left + separate_bundle.duration
}
""", {"g": kept({"t": {"type": "Timer"}})}, {"f": callee})
    assert "separate_bundle = f(timer: t).timer\n" in text
    assert "return separate_bundle.left + separate_bundle.duration" in text


def test_a_variant_match_binds_its_fields():
    text = lifted("""geometry graph pick(c: Bundle) -> Float {
  return IndexSwitch(SeparateBundle(c) -> (case: Int), (SeparateBundle(c) -> (at: Vector)).y, -1.0)
}
""", {"pick": kept({"c": {"type": "Command"}})})
    assert "graph pick(c: Command) -> Float" in text
    assert "return match c { Spawn(at): at.y, Quit: -1.0 }" in text


def test_a_table_read_and_written():
    text = lifted("""geometry graph hurt(enemies: Geometry) -> (enemies: Geometry) {
  return (enemies: StoreNamedAttribute[INT](enemies, name: "hp", value: NamedAttribute[INT](name: "hp").attribute - 1))
}
""", {"hurt": kept({"enemies": {"type": "Geometry(record: Enemy)"}}, {"enemies": {"type": "Geometry(record: Enemy)"}})})
    assert "hurt(enemies: Geometry(record: Enemy)) -> (enemies: Geometry(record: Enemy))" in text
    assert "enemies with (hp: enemies.hp - 1)" in text


def test_a_zone_carries_a_record():
    text = lifted("""geometry graph g() -> Int {
  counted = repeat(3, c: CombineBundle(left: 0.0, duration: 2.0)) -> {
    separate_bundle = SeparateBundle(c) -> (left: Float, duration: Float)
    return StoreBundleItem(bundle: c, path: "left", item: separate_bundle.left + separate_bundle.duration)
  }
  return SeparateBundle(counted) -> (left: Float)
}
""", {"g": kept()})
    assert "repeat(3, c: Timer(duration: 2.0))" in text
    assert "return c with (left: c.left + c.duration)" in text
    assert "return counted.c.left" in text


def test_a_text_without_kept_types_is_left_as_it_is():
    source = "geometry graph g(b: Bundle) -> Float {\n  return SeparateBundle(b) -> (x: Float)\n}\n"
    file = parse(source)
    lift(file, {}, {})
    assert to_source(file) == source


def test_interface_keeps_what_the_tree_cannot_say():
    file = lower(parse("""enum Mode(Idle, Walk)
record Box(min: Vector, max: Vector = (1.0, 1.0, 1.0))

geometry graph g(m: Mode, area: Box = Box(min: (0.0, 0.0, 0.0)), x: Float) -> (area: Box) {
  return (area: area)
}
"""))
    info = interface(file.graphs[0])
    assert info["types"] == ["enum Mode(Idle, Walk)", "record Box(min: Vector, max: Vector = (1.0, 1.0, 1.0))"]
    assert info["INPUT"] == {"m": {"type": "Mode"}, "area": {"type": "Box", "default": "Box(min: (0.0, 0.0, 0.0))"}}
    assert info["OUTPUT"] == {"area": {"type": "Box"}}
    assert interface(parse("geometry graph g() -> () {\n}\n").graphs[0]) is None
