import networkx as nx

def draw_normal_tree(normal_tree,cmg=None):
    if cmg == None:
        new_normal_tree = name_to_label(normal_tree)
        p = nx.drawing.nx_pydot.to_pydot(new_normal_tree)
        p.write_pdf('normal_tree.pdf')
    else:
        new_cmg = name_to_label(cmg)
        complete_tree = set_edge_colors(new_cmg,normal_tree)
        p = nx.drawing.nx_pydot.to_pydot(complete_tree)
        p.write_pdf('complete_tree.pdf')

def set_edge_colors(cmg,normal_tree):
    complete_tree = cmg.copy()
    edge_list = list(complete_tree.edges(data=True,keys=True))
    names_in_normal_tree = [edge[2]['name'] for edge in normal_tree.edges(data=True)]
    for edge in edge_list:
        element_name = edge[3]['name']
        if element_name in names_in_normal_tree:
            node1 = edge[0]
            node2 = edge[1]
            key = edge[2]
            complete_tree[node1][node2][key]['color'] = 'red'
    return complete_tree

def name_to_label(graph):
    if isinstance(graph,nx.classes.multigraph.MultiGraph):
        edge_list = list(graph.edges(data=True,keys=True))
        for edge in edge_list:
            element_name = edge[3]['name']
            node1 = edge[0]
            node2 = edge[1]
            key = edge[2]
            graph[node1][node2][key]['label'] = element_name
        return graph
    else:
        edge_list = list(graph.edges(data=True))
        for edge in edge_list:
            element_name = edge[2]['name']
            node1 = edge[0]
            node2 = edge[1]
            graph[node1][node2]['label'] = element_name
        return graph

def draw_circuit(cct):
    cct.draw('schematic.pdf')