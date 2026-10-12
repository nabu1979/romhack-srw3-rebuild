#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Supported candidate-only CLI for the frozen native snapshot runner."""
import argparse
from contract import CASES
from run_probe import run
def parser():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label');p.add_argument('--snapshot',required=True);p.add_argument('--case',choices=sorted(CASES),default='natural');p.add_argument('--frames',type=int,default=8000);p.add_argument('--timeout',type=int,default=480);return p
if __name__=='__main__':
 a=parser().parse_args();r=run(mode='candidate',**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
