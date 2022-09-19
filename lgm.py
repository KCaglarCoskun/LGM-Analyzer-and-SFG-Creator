import networkx as nx

def get_multigraph(cct, element_models = None):
    cmg = nx.MultiGraph()
    cmg.add_nodes_from(cct.node_list)
    node_map = cct.node_map
    for name, element in cct.elements.items():
        if len(element.nodenames) < 2:
            if element.classname.upper() == 'SBOX': # If the element is a switch
                get_model_information, get_model_name = element_models
                switch_model_name = get_model_name[name]
                switch_model = get_model_information[switch_model_name]
                specific_switch_info = switch_model[name]
                nodename1 = specific_switch_info['Node 1']
                nodename2 = specific_switch_info['Node 2']
            else:
                raise ValueError(f"The line '{element}' should not be in the .net file")
        elif element.classname.upper() == 'M': # If the element is a MOSFET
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
    components_prioritized = ['V','E','H','C','R','SBOX','D','M','M','L','F','G','I']
    edge_list = list(cmg.edges(data=True,keys=True))
    for node1, node2, key, edge_data in edge_list:
        element_name = edge_data['name']
        element = cct.elements[element_name]
        component = element.classname.upper()
        weight = components_prioritized.index(component) + 1 # The index() method only returns the first occurrence
        if component == 'M': # MOSFET whose gate is connected to their drain is prioritized with respect to other MOSFETs
            drain_node = element.nodenames[0]
            gate_node = element.nodenames[1]
            # source_node = element.nodenames[2]
            if drain_node != gate_node:
                weight += 1
        cmg.edges[(node1, node2, key)]['weight'] = weight
    
    return cmg

def get_tree(weighted_graph):
    # Find tree from circuit graph
    ct = nx.minimum_spanning_tree(weighted_graph, weight='weight', algorithm='kruskal')
    return nx.Graph(ct)