#!/usr/bin/env python3
"""Synthetic typed NBT shape tests, not game or player proof."""
import copy,unittest
from unittest.mock import patch
import crew120_stock_identity as m
def comp(x):return (10,x)
def lst(xs):return (9,(10,tuple(comp(x) for x in xs)))
def id_(n):return (11,(n,n+1,n+2,n+3))
def tree():
    uid,gid,sid=id_(1),id_(10),id_(20)
    stocks=[{"pos":(11,(0,2,-1)),"storage":comp({"type":(8,"create:simple"),"value":comp({"size":(3,27),"items":comp({})})})},
      {"pos":(11,(0,2,1)),"storage":comp({"type":(8,"create:simple"),"value":comp({"size":(3,27),"items":comp({"0":comp({"count":(3,3),"id":(8,"minecraft:iron_ingot")})})})})}]
    names=["create:small_bogey","create:controls","create:controls","create:red_seat","create:blue_seat","create:yellow_seat","create:green_seat","minecraft:barrel","minecraft:spruce_planks"]
    carriage={"FirstBogey":comp({"x":(3,1)}),"SecondBogey":comp({"x":(3,2)}),"Passengers":comp({}),"EntityPositioning":lst([{"items":lst(stocks)}]),"Entity":comp({"id":(8,"create:carriage_contraption"),"TrainId":uid,"Contraption":comp({"FrontControls":(1,1),"BackControls":(1,1),"Seats":lst([{}]*4),"Blocks":comp({"BlockList":lst([{}]*25),"Palette":lst([{"Name":(8,n)} for n in names])})})})}
    train={"Id":uid,"Graph":gid,"Station":sid,"DoubleEnded":(1,1),"Derailed":(1,0),"Speed":(6,0.0),"TargetSpeed":(6,0.0),"Fuel":(3,0),"Carriages":lst([carriage])}
    graph={"Id":gid,"Points":comp({"create:station":lst([{"Id":sid},{"Id":id_(30)},{"Id":id_(40)}])})}
    return {"data":comp({"RailGraphs":lst([graph]),"Trains":lst([train])})},train,stocks
class Test(unittest.TestCase):
    def inspect(self,root):
        with patch.object(m,"nbt",return_value=root):return m.inspect_train(b"synthetic")
    def test_exact(self):
        root,_,_=tree();v=self.inspect(root);self.assertEqual((v["fuel"],v["cargo"],v["mounted_storages"]),(0,3,2))
    def test_fuel(self):
        root,train,_=tree();train["Fuel"]=(3,1)
        with self.assertRaises(m.Refused):self.inspect(root)
    def test_cargo(self):
        root,_,stocks=tree();stocks[1]["storage"][1]["value"][1]["items"][1]["0"][1]["count"]=(3,2)
        with self.assertRaises(m.Refused):self.inspect(root)
    def test_duplicate(self):
        root,_,stocks=tree();stocks[1]["pos"]=stocks[0]["pos"]
        with self.assertRaises(m.Refused):self.inspect(root)
    def test_wrong_type(self):
        root,_,stocks=tree();stocks[0]["storage"][1]["type"]=(8,"create:vault")
        with self.assertRaises(m.Refused):self.inspect(root)
    def test_bad_gzip(self):
        with self.assertRaises(m.Refused):m.nbt(b"bad")
if __name__=="__main__":unittest.main()
