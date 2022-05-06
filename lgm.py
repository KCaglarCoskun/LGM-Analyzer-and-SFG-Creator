import networkx as nx

def get_multigraph(cct):
    cmg = nx.MultiGraph()
    cmg.add_nodes_from(cct.node_list)
    node_map = cct.node_map
    for name, element in cct.elements.items():
        if len(element.nodenames) < 2:
            raise ValueError(f"The line '{element}' should not be in the .net file")
        if element.classname.upper() == 'M': # If the element is a MOSFET
            nodename1 = node_map[element.nodenames[0]] # drain
            # nodename_gate = node_map[element.nodenames[1]] # gate
            nodename2 = node_map[element.nodenames[2]] # source
        else:
            nodename1 = node_map[element.nodenames[0]]
            nodename2 = node_map[element.nodenames[1]]
        cmg.add_edge(nodename1, nodename2, name=name, label=name)
    return cmg


def weighted_edges(cct,cmg):
    # E: Voltage Dependent Voltage Source
    # F: Current Dependent Current Source
    # G: Voltage Dependent Current Source
    # H: Current Dependent Voltage Source
    components_prioritized = ['V','E','H','C','R','D','M','L','F','G','I']
    edge_list = list(cmg.edges(data=True,keys=True))
    for edge in edge_list:
        element_name = edge[3]['name']
        element = cct.elements[element_name]
        component = element.classname.upper()
        weight = components_prioritized.index(component) + 1 # The index() method only returns the first occurrence
        cmg.edges[edge[0:-1]]['weight'] = weight
    
    return cmg

def get_tree(weighted_graph):
    # Find tree from circuit graph
    ct = nx.minimum_spanning_tree(weighted_graph, weight='weight', algorithm='kruskal')
    return nx.Graph(ct)