from collections import defaultdict,deque
from math import ceil
from time import perf_counter

class TrafficTelemetry:
    def __init__(self,capacity=500):
        self.events=deque(maxlen=capacity)
    def record(self,service,method,status,elapsed):
        self.events.append((service,method,status,round(elapsed*1000,2)))
    def summary(self):
        grouped=defaultdict(list)
        for service,method,status,ms in self.events:grouped[service].append((status,ms))
        return {"window":len(self.events),"services":{
            name:{"requests":len(items),"errors":sum(s>=500 for s,_ in items),
                "p95_ms":sorted(ms for _,ms in items)[ceil(.95*len(items))-1],
                "mean_ms":round(sum(ms for _,ms in items)/len(items),2)}
            for name,items in grouped.items()}}
