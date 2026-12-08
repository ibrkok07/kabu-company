import re, os
RAW=os.environ.get("YT_RAW","/tmp/claude-0/s/224659794516/scratchpad/yt/kt/")
PAT=re.compile(r'date\.push\( "([0-9-]+)" \);open\.push\( ([0-9.]+) \);close\.push\( ([0-9.]+) \);high\.push\( ([0-9.]+) \);low\.push\( ([0-9.]+) \);dekidaka\.push\( ([0-9.]+) \)')
def load(code):
    t=open(RAW+code+".html",encoding="utf-8").read()
    return [(d,float(o),float(c),float(h),float(l),float(v)) for d,o,c,h,l,v in PAT.findall(t)]
