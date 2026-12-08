import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import numpy as np
import pandas as pd
from contrail_lab.benchmark import load_benchmarks, select_under_budget
from contrail_lab.spatial import aggregate_spatial
from contrail_lab.incentives import Policy, assess, record_assessment
from contrail_lab.ml import split_data

ROOT=Path(__file__).resolve().parents[1]


class BenchmarkTests(unittest.TestCase):
    def setUp(self): self.df=load_benchmarks(ROOT/'data/reference/contrailbench_v1_benchmarks.csv')
    def test_real_snapshot(self):
        self.assertEqual(len(self.df),132)
        self.assertTrue(self.df.loc[self.df.region=='global','contrailwatch_hit_rate'].isna().all())
    def test_exposure_cap(self):
        selected=select_under_budget(self.df,.1)
        self.assertEqual(len(selected),12); self.assertTrue((selected.penalty<=.1).all())
    def test_no_extrapolation(self): self.assertTrue(select_under_budget(self.df,0).empty)
    def test_bad_cap(self):
        with self.assertRaises(ValueError): select_under_budget(self.df,float('nan'))
    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.csv'; pd.concat([self.df,self.df.iloc[:1]]).to_csv(p,index=False)
            with self.assertRaises(ValueError): load_benchmarks(p)


class SpatialTests(unittest.TestCase):
    def setUp(self): self.df=pd.read_csv(ROOT/'data/synthetic/spatial_contributions.csv')
    def test_sparse_mask(self):
        r=aggregate_spatial(self.df,min_days=3)
        self.assertTrue(r.loc[r.observation_days==1,'display_hit_rate'].isna().all())
    def test_ratio_of_sums(self):
        d=self.df.iloc[[0,2]].copy(); d.latitude=42; d.longitude=-72
        d['observed_pcr_area']=[100,900];d['observed_pcr_area_in_forecast_pcr']=[100,0]
        r=aggregate_spatial(d,min_days=1);self.assertAlmostEqual(r.iloc[0].hit_rate,.1)
    def test_no_observations_not_zero_accuracy(self):
        d=self.df.copy();d['observed_pcr_area']=0;d['observed_pcr_area_in_forecast_pcr']=0
        self.assertTrue(aggregate_spatial(d).hit_rate.isna().all())
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): aggregate_spatial(pd.concat([self.df,self.df.iloc[:1]]))
    def test_naive_time_rejected(self):
        d=self.df.copy();d.time='2024-01-01T12:00:00'
        with self.assertRaises(ValueError): aggregate_spatial(d)
    def test_dateline(self):
        d=self.df.iloc[:1].copy();d.longitude=180
        self.assertEqual(aggregate_spatial(d,min_days=1).iloc[0].lon_bin,-180)


class IncentiveTests(unittest.TestCase):
    def setUp(self): self.e=json.loads((ROOT/'data/synthetic/verified_assessments.json').read_text())[0]
    def test_illustrative_cap(self): self.assertEqual(assess(self.e,Policy())['amount_usd'],'100.00')
    def test_unknown_evidence_held(self):
        self.e['evidence_complete']='true';self.assertEqual(assess(self.e,Policy())['status'],'hold')
    def test_no_net_benefit(self):
        self.e['net_benefit_lower_bound_kg_co2e']='-1';self.assertEqual(assess(self.e,Policy())['amount_usd'],'0.00')
    def test_late_baseline(self):
        self.e['baseline_frozen_at']='2024-01-01T09:31:00Z';self.assertEqual(assess(self.e,Policy())['status'],'hold')
    def test_metric_mismatch(self):
        self.e['metric']='GWP20';self.assertEqual(assess(self.e,Policy())['status'],'hold')
    def test_exact_replay_and_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/'ledger.sqlite')
            a=record_assessment(p,self.e,Policy());b=record_assessment(p,self.e,Policy());self.assertEqual(a,b)
            self.e['incremental_cost_usd']='81'
            with self.assertRaises(ValueError): record_assessment(p,self.e,Policy())
            with sqlite3.connect(p) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assessments').fetchone()[0],1)


class MLTests(unittest.TestCase):
    def setUp(self):self.df=pd.read_csv(ROOT/'data/synthetic/ml_segments.csv')
    def test_temporal_gap(self):
        a,b,c=split_data(self.df);self.assertLess(a.time.max()+pd.Timedelta(days=1),b.time.min())
        self.assertLess(b.time.max()+pd.Timedelta(days=1),c.time.min())
    def test_probability_units(self):
        self.df.forecast_probability=50
        with self.assertRaises(ValueError):split_data(self.df)
    def test_flight_leakage(self):
        self.df.flight_id='SAME'
        with self.assertRaises(ValueError):split_data(self.df)
    def test_unknown_labels(self):
        self.df.loc[0,'label']=-1
        with self.assertRaises(ValueError):split_data(self.df)


if __name__=='__main__': unittest.main()
