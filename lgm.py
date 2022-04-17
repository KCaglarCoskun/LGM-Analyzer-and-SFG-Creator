# import lcapy as lc
import networkx as nx

def get_multigraph(cct):

    cmg = nx.MultiGraph()
    cmg.add_nodes_from(cct.node_list)
    node_map = cct.node_map
    for name in cct.branch_list:
        element = cct.elements[name]
        if len(element.nodenames) < 2:
            continue

        nodename1 = node_map[element.nodenames[0]]
        nodename2 = node_map[element.nodenames[1]]
        cmg.add_edge(nodename1, nodename2, name=name)

    return cmg


def weighted_edges(cct,cmg):
    # E: Voltage Dependent Voltage Source
    # F: Current Dependent Current Source
    # G: Voltage Dependent Current Source
    # H: Current Dependent Voltage Source
    components_prioritized = ['V','E','H','C','R','D','M','L','F','G','I']
    # component_elements = {component: [] for component in components_prioritized}
    edge_list = list(cmg.edges(data=True,keys=True))
    for edge in edge_list:
        element_name = edge[3]['name']
        element = cct.elements[element_name]
        component = element.classname.upper()
        # component_elements[component].append(element_name)
        weight = components_prioritized.index(component) + 1
        # Add attribute weight to edge:
        node1 = edge[0]
        node2 = edge[1]
        edge_key = edge[2]
        cmg[node1][node2][edge_key]['weight'] = weight
    
    return cmg

def get_tree(weighted_graph):
    # Find tree from circuit graph
    ct = nx.minimum_spanning_tree(weighted_graph, weight='weight', algorithm='kruskal')
    return nx.Graph(ct)