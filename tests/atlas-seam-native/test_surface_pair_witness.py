import unittest
from surface_pair_witness import fluid_kind,pair_kind,summarize,surface


class Surface(unittest.TestCase):
    def test_explicit_and_unknown(self):
        for state,result in (
            ({"Name":"minecraft:water","Properties":{"level":"9"}},"water_block"),
            ({"Name":"minecraft:oak_leaves","Properties":{"waterlogged":"true"}},"waterlogged"),
            ({"Name":"minecraft:oak_leaves","Properties":{"waterlogged":"false"}},"dry"),
            ({"Name":"minecraft:oak_leaves","Properties":{"waterlogged":"invalid"}},"unknown"),
            ({"Name":"minecraft:kelp"},"unknown"),
            ({"Name":"minecraft:ice"},"unknown"),
            ({"Name":"example:stone","Properties":{"waterlogged":"true"}},"unknown"),
            ({"Name":"minecraft:cave_air"},"air")):
            self.assertEqual(fluid_kind(state),result)
        self.assertEqual(pair_kind((4,"waterlogged"),(4,"water_block")),"wet")
        self.assertEqual(pair_kind((4,"dry"),(4,"waterlogged")),"mixed")
        self.assertEqual(pair_kind((4,"unknown"),(4,"water_block")),"unknown")

    def test_shallow_cube_after_air_sections(self):
        sections=[{"Y":y} for y in range(-4,20)]
        sections[4]["block_states"]={"palette":[{"Name":"minecraft:water"}]}
        top=surface({"sections":sections})
        self.assertEqual(top,[(15,"water_block")]*256)
        self.assertEqual(surface({"sections":[{"Y":y} for y in range(-4,20)]}),[(None,"unknown")]*256)

    def test_incomplete_neighbor_faces_are_not_dry(self):
        x=[(10,"dry")]*256
        r=summarize({(0,0):x},{(0,0):"full",(1,0):"surface"})
        self.assertEqual(r["incomplete_faces"],dict(adjacent_non_full_records=1,adjacent_absent_records=3))
        self.assertEqual(r["side_column_pairs"],0)

    def test_unique_east_south_pairs_and_indexing(self):
        center=[(0,"dry")]*256
        east=[(3,"unknown")]*256
        south=[(9,"unknown")]*256
        for i in range(16):
            east[16*i]=(1,"water_block")
            south[i]=(2,"dry")
        out=summarize({(0,0):center,(1,0):east,(0,1):south})
        self.assertEqual((out["full_adjacent_chunk_pairs"],out["side_column_pairs"]),(2,32))
        self.assertEqual(out["across_face_pair_kinds"],dict(dry=16,wet=0,mixed=16,unknown=0))
        self.assertEqual(out["rough_surface_delta"],dict(pairs_with_top=32,max=2,total=48,zero=0))


if __name__=="__main__":
    unittest.main()
