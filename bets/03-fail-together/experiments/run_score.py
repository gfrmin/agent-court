# run the holder's scorer on the public split with one process instead of four (the machine is shared)
import sys, runpy
sys.path.insert(0,'jobs/03')
import score
score.PROCS=1
sys.argv=['score.py','--public-split',sys.argv[1],sys.argv[2]]
score.main()
