#!/usr/bin/env python3
"""Synthetic drainage seams only."""
import copy
import importlib.util
import pathlib
import unittest

P=pathlib.Path(__file__).resolve().parents[1]/'tools'/'atlas-drainage-seam-review.py'
S=importlib.util.spec_from_file_location('seam_test',P)
M=importlib.util.module_from_spec(S);S.loader.exec_module(M)

def grid(relief):
    return {'version':1,'context':{'world_pin':'a'*64,'relief_pin':relief*64,
              'dimension':'synthetic:test','revision':1},'grid':{'width':2,'height':2},
            'sea_level':0,'tiles':[{'id':'tile-'+str(i),'at':[i%2,i//2],
            'height':10,'kind':'closed-sink','receiver':None,'face':None,'basin':'basin-'+str(i)}
            for i in range(4)]}
def pin(d):
    return {'diagram':d,'expected_evidence':M.D.review(d)['evidence']}
def candidate(axis='east'):
    a=grid('b');b=grid('c')
    a['tiles'][1 if axis=='east' else 2].update(kind='extension-exit',face=axis,basin=None)
    return {'version':1,'axis':axis,'retained':pin(a),'addition':pin(b),
            'joins':[{'from_side':'retained','slot':0}]}

class Cases(unittest.TestCase):
    def test_east_and_south(self):
        for axis in ('east','south'):
            d=candidate(axis);before=copy.deepcopy(d);r=M.composition(d)
            self.assertEqual((r['status'],r['tiles'],r['joins'],r['held_tiles']),
                             ('diagram-consistent',8,1,0))
            self.assertEqual(d,before)
    def test_pins_row_permutation(self):
        d=candidate();r=M.composition(d)
        for k in ('retained','addition'):d[k]['diagram']['tiles'].reverse()
        self.assertEqual(M.composition(d),r)
    def test_missing_join_is_held(self):
        d=candidate();d['joins']=[]
        self.assertEqual(M.composition(d)['status'],'held-unpaired-seam')
    def test_upstream_unknown_outer_exit_survives(self):
        d=candidate();a=d['addition']['diagram']
        a['tiles'][0].update(kind='flow',receiver='tile-1',basin=None)
        a['tiles'][1].update(kind='unknown-exit',basin=None,face='east')
        d['addition']=pin(a)
        r=M.composition(d);self.assertEqual((r['status'],r['held_tiles']),('held-open-drainage',3))
    def test_uphill_refused(self):
        d=candidate();a=d['addition']['diagram'];a['tiles'][0]['height']=11;d['addition']=pin(a)
        with self.assertRaises(ValueError):M.composition(d)
    def test_reciprocal_across_equal_height_refused(self):
        d=candidate();a=d['addition']['diagram']
        a['tiles'][0].update(kind='extension-exit',basin=None,face='west');d['addition']=pin(a)
        d['joins'].append({'from_side':'addition','slot':0})
        with self.assertRaises(ValueError):M.composition(d)
    def test_unpaired_hold_precedes_cycle_diagnosis(self):
        d=candidate();a=d['retained']['diagram'];b=d['addition']['diagram']
        a['tiles'][3].update(kind='extension-exit',basin=None,face='east')
        b['tiles'][0].update(kind='extension-exit',basin=None,face='west')
        d['retained']=pin(a);d['addition']=pin(b)
        d['joins'].append({'from_side':'addition','slot':0})
        r=M.composition(d)
        self.assertEqual((r['status'],r['unpaired_internal_outlets']),('held-unpaired-seam',1))
        self.assertNotIn('held_tiles',r)

    def test_duplicate_join_refused(self):
        d=candidate();d['joins']*=2
        with self.assertRaises(ValueError):M.composition(d)
    def test_unrelated_pin_or_context_refused(self):
        d=candidate();d['retained']['expected_evidence']='0'*64
        with self.assertRaises(ValueError):M.composition(d)
        d=candidate();a=d['addition']['diagram'];a['context']['revision']=2;d['addition']=pin(a)
        with self.assertRaises(ValueError):M.composition(d)
    def test_not_a_declared_extension(self):
        d=candidate();a=d['retained']['diagram']
        a['tiles'][1].update(kind='ocean',height=0);d['retained']=pin(a)
        with self.assertRaises(ValueError):M.composition(d)
        d['joins']=[]
        self.assertEqual(M.composition(d)['status'],'held-unpaired-seam')
    def test_output_is_aggregate(self):
        r=M.composition(candidate())
        self.assertEqual(r['authority'],'none')
        self.assertNotIn('synthetic:test',repr(r))
        self.assertNotIn('tile-',repr(r))

if __name__=='__main__':unittest.main()
