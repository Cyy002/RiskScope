"""Build the blinded M1-M3 pack for an after-only rerun, reusing a3_adjudication_pack
unchanged except that collect() accepts a single 'after' arm (the final rerun has no
before arm). Same guide, same rubric fields, same leak scan, same key/commitment."""
import inspect, sys, textwrap
tools = sys.argv[1]
sys.path.insert(0, tools)
import a3_adjudication_pack as p
src = textwrap.dedent(inspect.getsource(p.collect))
old = "for arm in ('before', 'after')"
assert src.count(old) == 1
exec(compile(src.replace(old, "for arm in ('after',)"), p.__file__, 'exec'), p.__dict__)
root, cases, pack_dir, key_dir = sys.argv[2:6]
print(p.build(root, pack_dir, key_dir, cases, expected_rows=24, expected_controls=2))
