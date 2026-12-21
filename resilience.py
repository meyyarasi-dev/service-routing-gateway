import time
from collections import defaultdict, OrderedDict
from dataclasses import dataclass

@dataclass
class Circuit:
    failures: int=0
    until: float=0
    probing: bool=False

class Resilience:
    def __init__(self, threshold=3, cooldown=20, cache_ttl=15, max_entries=128):
        self.threshold=threshold
        self.cooldown=cooldown
        self.cache_ttl=cache_ttl
        self.max_entries=max_entries
        self.circuits=defaultdict(Circuit)
        self.cache=OrderedDict()
        self.stats=defaultdict(int)

    def admit(self, service):
        circuit=self.circuits[service]
        if circuit.until:
            if time.monotonic()<circuit.until or circuit.probing:
                self.stats["circuit_rejected"]+=1
                return False
            circuit.probing=True
        return True

    def record(self,service,success):
        circuit=self.circuits[service]
        if success:
            self.circuits[service]=Circuit()
        else:
            circuit.failures+=1
            circuit.probing=False
            if circuit.failures>=self.threshold:
                circuit.until=time.monotonic()+self.cooldown
            self.stats["upstream_failures"]+=1

    def get(self,key):
        item=self.cache.get(key)
        if item and item[0]>time.monotonic():
            self.stats["cache_hits"]+=1
            self.cache.move_to_end(key)
            return item[1]
        self.cache.pop(key,None)
        self.stats["cache_misses"]+=1
        return None

    def put(self,key,value):
        self.cache[key]=(time.monotonic()+self.cache_ttl,value)
        self.cache.move_to_end(key)
        while len(self.cache)>self.max_entries:
            self.cache.popitem(last=False)

    def invalidate(self,service):
        for key in list(self.cache):
            if key[0]==service:
                del self.cache[key]

    def report(self):
        return {"counters":dict(self.stats),"cached_entries":len(self.cache),
                "circuits":{service:{"failures":c.failures,"state":"open" if c.until>time.monotonic() else "half-open" if c.until else "closed"} for service,c in self.circuits.items()}}
