import networkx as nx

def draw_normal_tree(normal_tree):
    new_normal_tree = name_to_label(normal_tree)
    p = nx.drawing.nx_pydot.to_pydot(new_normal_tree)
    p.write_png('normal_tree.png')

def name_to_label(normal_tree):
    edge_list = list(normal_tree.edges(data=True))
    for edge in edge_list:
        element_name = edge[2]['name']
        node1 = edge[0]
        node2 = edge[1]
        normal_tree[node1][node2]['label'] = element_name
    return normal_tree

def draw_circuit(cct):
    cct.draw('schematic.pdf')