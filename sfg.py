from matplotlib import cm
import networkx as nx
import sympy
from collections import defaultdict

def get_sfg(cct, cmg: nx.MultiGraph, normal_tree: nx.Graph):
    SFG = nx.MultiDiGraph()
    components = {'V','E','H','C','R','D','M','L','F','G','I'}
    components_with_reverse_voltage_current_orientation = {'V'}
    element_names_in_normal_tree = {edge[2]['name'] for edge in normal_tree.edges(data=True)}
    element_names_in_tree_links = {edge[2]['name']
                                   for edge in cmg.edges(data=True)
                                   if edge[2]['name'] not in element_names_in_normal_tree}

    # The following two are generated during node generation to be used during
    # edge generation
    get_source_node_of_variable = dict()
    get_destination_nodes_of_variable = defaultdict(list)

    # The following multigraph is used to find cycles for KVL equations.
    multi_normal_tree = nx.MultiGraph(normal_tree)

    # Here we create a multigraph that is used to find minimum cuts for KCL equations.
    cmg_with_capacity = cmg.copy()
    capacity_of_edge = dict()
    for edge in cmg_with_capacity.edges(keys=True):
        name = cmg_with_capacity.edges[edge]['name']
        if name in element_names_in_normal_tree:
            capacity_of_edge[edge] = {'capacity':1}
        else:
            capacity_of_edge[edge] = {'capacity':0}
    nx.set_edge_attributes(cmg_with_capacity,capacity_of_edge)

    # The following multigraph is used to find cycles for KVL equations.
    normal_tree_for_KCL = normal_tree.copy()
        
        # if edge in normal_tree

    voltage_orientation_of_element = dict()
    # Get orientation of elements
    for name in cct.branch_list:
        element = cct.elements[name]
        edge = (element.nodes[0].rootname,element.nodes[1].rootname)
        voltage_orientation_of_element[name] = edge

    # Add nodes
    t = sympy.symbols('t')
    # for name in cct.branch_list:
    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        oriented_edge = voltage_orientation_of_element[name]
        element = cct.elements[name]
        node = element
        component = element.classname
        element_parameter = sympy.symbols(name)

        voltage_variable = sympy.symbols(f'V_{name}')
        current_variable = sympy.symbols(f'I_{name}')
        input_variable_1 = sympy.symbols(f'x_1')
        input_variable_2 = sympy.symbols(f'x_2')
        input_variable_3 = sympy.symbols(f'x_3')

        is_in_normal_tree = name in element_names_in_normal_tree

        # Add nodes for elemental equations
        if is_in_normal_tree:
            get_source_node_of_variable[voltage_variable] = node
        else:
            get_source_node_of_variable[current_variable] = node

        match (component, is_in_normal_tree):
            case ('V',True):
                function = None
                label = 'input'
            case ('C',True):
                # input_variable_1 is current_variable
                function = sympy.Integral(input_variable_1/element_parameter,t)
                get_destination_nodes_of_variable[current_variable].append(node)
                label=f"${sympy.latex(function)}$"
            case ('R',True):
                # input_variable_1 is current_variable
                function = element_parameter*input_variable_1
                get_destination_nodes_of_variable[current_variable].append(node)
                label=f"${sympy.latex(function)}$"
            case ('R',False):
                # input_variable_1 is voltage_variable
                function = input_variable_1/element_parameter
                get_destination_nodes_of_variable[voltage_variable].append(node)
                label=f"${sympy.latex(function)}$"
            case ('L',False):
                # input_variable_1 is voltage_variable
                function = sympy.Integral(input_variable_1/element_parameter,t)
                get_destination_nodes_of_variable[voltage_variable].append(node)
                label=f"${sympy.latex(function)}$"
        SFG.add_node(node,fun=function,label=label)

        # Add nodes for compatibility equations (KVL)
        if not is_in_normal_tree:
            label = r"$\sum$"
            function = "sum"
            node = (element,"KVL")
            get_source_node_of_variable[voltage_variable] = node
            SFG.add_node(node,fun=function,label=label)
            # Find edges in cycle
            ## Add edge to normal tree
            multi_normal_tree.add_edge(*oriented_edge)
            ## Get cycle with orientations
            cycle = nx.find_cycle(multi_normal_tree, source=(*oriented_edge,1))
            ## Remove edge from normal tree
            try:
                multi_normal_tree.remove_edge(*oriented_edge,key=1)
            except:
                multi_normal_tree.remove_edge(*oriented_edge,key=0)
            # Add destinations for positive voltage variables
            for cycle_element_edge in cycle[0:-1]:
                cycle_element_name = multi_normal_tree.edges[cycle_element_edge]['name']
                cycle_voltage_variable = sympy.symbols(f'V_{cycle_element_name}')
                if cycle_element_edge[0:2] == voltage_orientation_of_element[cycle_element_name]:
                    get_destination_nodes_of_variable[cycle_voltage_variable].append(node)
            # Add nodes and edges for negative voltage variables
                else:
                    # Add -1 nodes
                    minus_1_node = (element,"KVL",cycle_element_name)
                    minus_1_function = -input_variable_1
                    minus_1_label=f"${sympy.latex(minus_1_function)}$"
                    SFG.add_node(minus_1_node,fun=minus_1_function,label=minus_1_label)
                    # Add destinations for -1 nodes
                    get_destination_nodes_of_variable[cycle_voltage_variable].append(minus_1_node)
                    # Create - variables
                    minus_1_variable = sympy.symbols(f'-V_{cycle_element_name}')
                    # Add source and destination for - variables
                    get_source_node_of_variable[minus_1_variable] = minus_1_node
                    get_destination_nodes_of_variable[minus_1_variable].append(node)
        
        # Add nodes for continuity equations (KCL)
        elif component != 'V': # if is_in_normal_tree:
            label = r"$\sum$"
            function = "sum"
            node = (element,"KCL")
            get_source_node_of_variable[current_variable] = node
            SFG.add_node(node,fun=function,label=label)
            
            # remove main edge from normal tree
            normal_tree_for_KCL.remove_edge(*cmg_edge[0:2])
            # find the 2 groups of connected nodes as positive side and negative side
            positive_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[0])
            negative_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[1])
            # find elements between the two sides
            positive_current_elements = []
            negative_current_elements = []
            for kcl_element_name in element_names_in_tree_links:
                kcl_element_edge = voltage_orientation_of_element[kcl_element_name]
                kcl_element = cct.elements[kcl_element_name]
                kcl_component = kcl_element.classname
                if kcl_element_edge[0] in positive_side_nodes and kcl_element_edge[1] in negative_side_nodes:
                    same_orientation = True
                elif kcl_element_edge[0] in negative_side_nodes and kcl_element_edge[1] in positive_side_nodes:
                    same_orientation = False
                else:
                    break
                if kcl_component in components_with_reverse_voltage_current_orientation:
                    same_orientation = not same_orientation
                if same_orientation:
                    negative_current_elements.append(kcl_element_name)
                else:
                    positive_current_elements.append(kcl_element_name)

            # Add destinations for positive current variables
            for positive_current_element_name in positive_current_elements:
                positive_current_variable = sympy.symbols(f'I_{positive_current_element_name}')
                get_destination_nodes_of_variable[positive_current_variable].append(node)
                
            # Add nodes and edges for negative current variables
            for negative_current_element_name in negative_current_elements:
                negative_current_variable = sympy.symbols(f'I_{negative_current_element_name}')
                # Add -1 nodes
                minus_1_node = (element,"KCL",negative_current_element_name)
                minus_1_function = -input_variable_1
                minus_1_label=f"${sympy.latex(minus_1_function)}$"
                SFG.add_node(minus_1_node,fun=minus_1_function,label=minus_1_label)
                # Add destinations for -1 nodes
                get_destination_nodes_of_variable[negative_current_variable].append(minus_1_node)
                # Create - variables
                minus_1_variable = sympy.symbols(f'-I_{negative_current_element_name}')
                # Add source and destination for - variables
                get_source_node_of_variable[minus_1_variable] = minus_1_node
                get_destination_nodes_of_variable[minus_1_variable].append(node)

            normal_tree_for_KCL.add_edge(*cmg_edge[0:2])
        
    # Add edges
    for variable in get_source_node_of_variable.keys():
        source = get_source_node_of_variable[variable]
        for destination in get_destination_nodes_of_variable[variable]:
            SFG.add_edge(source,destination,label=variable)

    return SFG