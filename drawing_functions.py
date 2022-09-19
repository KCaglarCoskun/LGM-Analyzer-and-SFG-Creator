import pydot
import networkx as nx
from math import dist

def normalize_pos(pos):
    max_x = max([n_pos[0] for n_pos in pos.values()])
    min_x = min([n_pos[0] for n_pos in pos.values()])
    max_y = max([n_pos[1] for n_pos in pos.values()])
    min_y = min([n_pos[1] for n_pos in pos.values()])
    new_min, new_max = (-1,1)
    for n, n_pos in pos.items():
        new_pos_x = (n_pos[0]*(new_max - new_min) - min_x*new_max + max_x*new_min)/max((max_x - min_x),1e-3)
        new_pos_y = (n_pos[1]*(new_max - new_min) - min_y*new_max + max_y*new_min)/max((max_y - min_y),1e-3)
        pos[n] = (new_pos_x, new_pos_y)
    return pos

def get_position_format(node_poss,figure_size = (5,5)):
    # scale is from the normalized [-1,1] values to inches
    for key, val in node_poss.items():
        x_pos = val[0]*figure_size[0]/2
        y_pos = val[1]*figure_size[1]/2
        node_poss[key] = f'{x_pos},{y_pos}!'
    return node_poss

def get_edge_position_format(edge_poss,figure_size = (5,5)):
    # scale is from the normalized [-1,1] values to inches
    for key, val in edge_poss.items():
        control_poss = val.copy()
        for i_control_pos, control_pos in enumerate(control_poss):
            x_pos = control_pos[0]*figure_size[0]/2
            y_pos = control_pos[1]*figure_size[1]/2
            control_poss[i_control_pos] = f'{x_pos},{y_pos}'
            if i_control_pos == len(control_poss) - 1:
                e_pos = f'e,{x_pos},{y_pos}'
        control_poss.insert(0,e_pos)
        edge_poss[key] = ' '.join(control_poss)
    return edge_poss

def adjust_for_publisher_style(p : pydot.Dot,nx_nodesize = 300,for_dot2tex = False,publisher = 'None',font_size : str = '10pt'):
    if publisher in {'None','IEEE'}:
        fontname = 'Times-Roman'
    elif publisher in {'MDPI'}:
        fontname = 'Palatino Linotype'
    p.obj_dict['attributes']['margin'] = '0'
    p.obj_dict['attributes']['pad'] = '0'
    nx_noderadius = (nx_nodesize / 3.14159265359)**0.5
    pt_to_inch = 1/72
    for n in p.get_node_list():
        n.obj_dict['attributes']['fontname'] = fontname
        n.obj_dict['attributes']['fontsize'] = font_size
        n.obj_dict['attributes']['height'] = nx_noderadius*2*pt_to_inch
        n.obj_dict['attributes']['width'] = nx_noderadius*2*pt_to_inch
        n.obj_dict['attributes']['fixedsize'] = 'True'
        # n.obj_dict['attributes']['margin'] = '0.01,0.01'
        n.obj_dict['attributes']['shape'] = 'circle'
        if not for_dot2tex:
            n.obj_dict['attributes']['style'] = 'filled'
            n.obj_dict['attributes']['color'] = '#cccccc'
    for e in p.get_edge_list():
        e.obj_dict['attributes']['fontname'] = fontname
        e.obj_dict['attributes']['fontsize'] = '10pt'

# gets x,y positions from strings like '-2.0,0.25!'
def get_xy_pos(pos_string : str):
    comma_index = pos_string.index(',')
    x = float(pos_string[:comma_index])
    y = float(pos_string[comma_index + 1:-1])
    return (x,y)

# Calculates appropriate distances to center headlabels for Graphviz
def get_label_distances_for_single_edge_graph(graph : nx.MultiGraph, pos, nx_nodesize = 300):
    nx_noderadius_in_pt = (nx_nodesize / 3.14159265359)**0.5
    label_dist_dict = dict()
    for edge in graph.edges(keys=True):
        pos1 = get_xy_pos(pos[edge[0]])
        pos2 = get_xy_pos(pos[edge[1]])
        half_distance_in_inch  = dist(pos1,pos2)/2 # in inches
        half_distance_in_pt = 72*half_distance_in_inch - nx_noderadius_in_pt
        half_distance_multiplicative_factor = half_distance_in_pt/10
        label_dist_dict[edge] = half_distance_multiplicative_factor
    return label_dist_dict