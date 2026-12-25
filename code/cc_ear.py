"""cc_ear.py: shot 68, the lamp 'Occluded sun' paints a pale oval on the left cheek. Found by switching every lamp off in turn. Black it out."""
def apply(s,c):
    n=[]
    for o in s.objects:
        if o.type=='LIGHT' and 'Occluded sun' in o.name:
            o.data.color=(0.,0.,0.);n.append(o.name)
            if o.data.use_nodes:
                for q in o.data.node_tree.nodes:
                    if q.type=='EMISSION':
                        for l in list(q.inputs['Strength'].links):o.data.node_tree.links.remove(l)
                        q.inputs['Strength'].default_value=0.
    return {'lamps':n}
