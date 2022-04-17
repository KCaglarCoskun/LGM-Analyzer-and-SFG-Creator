# from xml.sax.xmlreader import AttributesImpl
import networkx as nx
from .drawing_functions import adjust_for_chips_journal

def draw_normal_tree(normal_tree,cmg=None,pos=None):

    if cmg == None:
        labeled_graph = name_to_label(normal_tree)
    else:
        labeled_graph = name_to_label(cmg, label_type = 'headlabel')
        labeled_graph = emph_normal_tree_edges(labeled_graph,normal_tree)

    # Remove edge weights
    for _, _, data in labeled_graph.edges(data=True):
        if 'weight' in data:
            del data['weight']
        
    if pos != None:
        nx.set_node_attributes(labeled_graph,pos,'pos')
    p = nx.drawing.nx_pydot.to_pydot(labeled_graph)
    p.obj_dict['attributes']['splines'] = 'true'
    p.obj_dict['attributes']['sep'] = 100
    adjust_for_chips_journal(p)
    if pos == None:
        p.write_pdf('normal_tree.pdf')
    else:
        p.write_pdf('normal_tree.pdf',prog='neato')
        # p.write_pdf('normal_tree.pdf')

def emph_normal_tree_edges(cmg,normal_tree):
    complete_tree = cmg.copy()
    edge_list = list(complete_tree.edges(data=True,keys=True))
    names_in_normal_tree = [edge[2]['name'] for edge in normal_tree.edges(data=True)]
    for edge in edge_list:
        element_name = edge[3]['name']
        node1 = edge[0]
        node2 = edge[1]
        key = edge[2]
        if element_name in names_in_normal_tree:
            # complete_tree[node1][node2][key]['color'] = 'red'
            complete_tree[node1][node2][key]['penwidth'] = 3
        else:
            # complete_tree[node1][node2][key]['style'] = 'dashed'
            complete_tree[node1][node2][key]['penwidth'] = 1
    return complete_tree
    
def nodes_for_labels(graph):
    edge_list = list(graph.edges(data=True,keys=True))
    for edge in edge_list:
        element_name = edge[3]['name']
        node1 = edge[0]
        node2 = edge[1]
        key = edge[2]
        node_int = f'{node1}{node2}{key}'
        graph.remove_edge(node1,node2,key)
        new_edges = [
            (node1,node_int,{'name':element_name}),
            (node_int,node2,{'name':element_name})
        ]
        graph.add_edges_from(new_edges)
        graph.nodes[node_int]['label'] = element_name
    return graph

def name_to_label(graph, label_type = 'label'):
    if label_type == 'headlabel':
        edge_list = list(graph.edges(data=True,keys=True))
        for node1, node2, key, atts in edge_list:
            # element_name = edge[3]['name']
            # node1 = edge[0]
            # node2 = edge[1]
            # key = edge[2]
            element_name = atts['name']
            graph[node1][node2][key]['headlabel'] = f"""<
    <table border="0" cellborder="0">
        <tr>
            <td bgcolor="white" style="rounded">{element_name}</td>
        </tr>
    </table>>"""
            # <td bgcolor="white" style="rounded" cellpadding="1">{element_name}</td>
            graph[node1][node2][key]['labeldistance'] = 2
            graph[node1][node2][key]['labelangle'] = 0
        return graph
    elif isinstance(graph,nx.classes.multigraph.MultiGraph):
        edge_list = list(graph.edges(data=True,keys=True))
        for edge in edge_list:
            element_name = edge[3]['name']
            node1 = edge[0]
            node2 = edge[1]
            key = edge[2]
            graph[node1][node2][key][label_type] = element_name
        return graph
    else:
        edge_list = list(graph.edges(data=True))
        for edge in edge_list:
            element_name = edge[2]['name']
            node1 = edge[0]
            node2 = edge[1]
            graph[node1][node2][label_type] = element_name
        return graph

def draw_circuit(cct):
    cct.draw('schematic.pdf')