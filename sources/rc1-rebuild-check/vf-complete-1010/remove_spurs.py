"""Remove matched near-collinear vertices that create tiny crossing loops."""
import numpy as np

FRACTIONS = tuple(np.arange(1,9)/8)

def probe_outlines(outlines):
    yield outlines[0]
    for left,right in zip(outlines,outlines[1:]):
        for t in FRACTIONS:
            interpolated = [a+(b-a)*t for a,b in zip(left,right)]
            for precision in (1,256):
                yield [np.floor(ring*precision+.5).astype(np.int64) for ring in interpolated]


def first_crossing(rings):
    starts=np.r_[0,np.cumsum([len(r) for r in rings])]
    a=np.concatenate(rings)
    b=np.concatenate([np.roll(r,-1,axis=0) for r in rings])
    low,high=np.minimum(a,b),np.maximum(a,b)
    for start in range(0,len(a),128):
        stop=min(start+128,len(a))
        possible=(low[start:stop,None,0]<=high[None,:,0]) & (high[start:stop,None,0]>=low[None,:,0])
        possible&=(low[start:stop,None,1]<=high[None,:,1]) & (high[start:stop,None,1]>=low[None,:,1])
        possible&=np.arange(start,stop)[:,None]<np.arange(len(a))[None,:]
        i,j=np.nonzero(possible)
        i+=start
        def side(u,v,p):
            v,p=v-u,p-u
            return v[...,0]*p[...,1]-v[...,1]*p[...,0]
        def opposite(x,y):
            return (x<0)&(y>0) | (x>0)&(y<0)
        hits=np.flatnonzero(opposite(side(a[i],b[i],a[j]),side(a[i],b[i],b[j])) &
                            opposite(side(a[j],b[j],a[i]),side(a[j],b[j],b[i])))
        if len(hits):
            edges=[]
            for point in (i[hits[0]],j[hits[0]]):
                ring=np.searchsorted(starts,point,side='right')-1
                edges.append((ring,point-starts[ring]))
            return edges


def chord_distance(points, a, b):
    direction=b-a
    squared=np.dot(direction,direction)
    if not squared:
        return np.linalg.norm(points-a,axis=1)
    parameter=np.clip(((points-a)@direction)/squared,0,1)
    return np.linalg.norm(points-a-parameter[:,None]*direction,axis=1)


def remove_spurs(outlines, tolerance=8, max_repairs=60):
    retained=[np.arange(len(ring)) for ring in outlines[0]]
    removed=0
    while True:
        result=[[ring[keep] for ring,keep in zip(master,retained)] for master in outlines]
        crossing=next(((probe,edges) for probe in probe_outlines(result)
                       if (edges:=first_crossing(probe)) is not None),None)
        if crossing is None:
            return result, removed
        if removed>=max_repairs:
            raise ValueError('too many near-collinear repairs')
        probe,edges=crossing
        options=[]
        for ring_index, edge_index in edges:
            keep=retained[ring_index]
            if len(keep)<=3:
                continue
            for index in {(edge_index+offset)%len(keep) for offset in (-1,0,1,2)}:
                first,last=keep[index-1],keep[(index+1)%len(keep)]
                original=outlines[0][ring_index]
                between=(np.arange((last-first)%len(original)+1)+first)%len(original)
                deviation=max(chord_distance(master[ring_index][between],
                                             master[ring_index][first], master[ring_index][last]).max()
                              for master in outlines)
                if deviation<=tolerance:
                    # Break ties in favor of eliminating the crossing in this probe.
                    trial=list(probe)
                    trial[ring_index]=np.delete(trial[ring_index],index,axis=0)
                    new_crossing=first_crossing(trial)
                    options.append((new_crossing is not None,deviation,ring_index,index))
        if not options:
            raise ValueError('crossing exceeds the source-outline tolerance')
        _,_,ring_index,index=min(options)
        retained[ring_index]=np.delete(retained[ring_index],index)
        removed+=1
