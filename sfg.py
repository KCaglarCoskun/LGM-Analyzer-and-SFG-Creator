import networkx as nx
import sympy
from collections import defaultdict

def add_minus_1_node(SFG,node,minus_1_variable_name,input_variable_1,
                     get_source_node_of_variable,get_destination_nodes_of_variable):
    minus_1_node = (node,minus_1_variable_name)
    minus_1_function = -input_variable_1
    SFG.add_node(minus_1_node,fun=minus_1_function)
    # Add destinations for -1 nodes
    minus_1_voltage_variable = sympy.symbols(minus_1_variable_name)
    get_destination_nodes_of_variable[minus_1_voltage_variable].append(minus_1_node)
    # Create - variables
    minus_1_variable = sympy.symbols(f'-{minus_1_variable_name}')
    # Add source and destination for - variables
    get_source_node_of_variable[minus_1_variable] = minus_1_node
    get_destination_nodes_of_variable[minus_1_variable].append(node)

def get_sfg(cct, cmg: nx.MultiGraph, normal_tree: nx.Graph, element_models):
    SFG = nx.MultiDiGraph()
    components_with_reverse_voltage_current_orientation = {'V'}
    source_components = {'V','E','H','F','G','I'}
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

    # The following multigraph is used to find cutsets for KCL equations.
    normal_tree_for_KCL = normal_tree.copy()

    voltage_orientation_of_element = dict()
    # Get orientation of elements
    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        element = cct.elements[name]
        edge = (element.nodes[0].rootname,element.nodes[1].rootname)
        voltage_orientation_of_element[name] = edge
    
    model_information, get_model = element_models

    # Add nodes
    t = sympy.symbols('t')
    implemented_components = ['V','E','C','R','D','L','I']
    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        element = cct.elements[name]
        component = element.classname
        if component not in implemented_components:
            # raise Exception(f"Component {component} not implemented")
            continue
        oriented_edge = voltage_orientation_of_element[name]
        node = element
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
            case ('E',True):
                controlling_nodes = element.nodenames[2:]
                path = list(nx.all_simple_paths(normal_tree, source=controlling_nodes[0], target=controlling_nodes[1]))[0]
                for i, first_node in enumerate(path[:-1]):
                    second_node = path[i+1]
                    e_edge = (first_node, second_node)
                    e_name = normal_tree.edges[e_edge]['name']
                    if e_edge == voltage_orientation_of_element[e_name]:
                    # Add destinations for positive voltage variables
                        e_voltage_variable = sympy.symbols(f'V_{e_name}')
                        get_destination_nodes_of_variable[e_voltage_variable].append(node)
                    else:
                    # Add nodes and edges for negative voltage variables
                        e_variable_name = f'V_{e_name}'
                        add_minus_1_node(SFG,node,e_variable_name,input_variable_1,
                                        get_source_node_of_variable,get_destination_nodes_of_variable)
                function = "sum"
            case ('C',True):
                # input_variable_1 is current_variable
                function = sympy.Integral(input_variable_1/element_parameter,t)
                get_destination_nodes_of_variable[current_variable].append(node)
            case ('R',True):
                # input_variable_1 is current_variable
                function = element_parameter*input_variable_1
                get_destination_nodes_of_variable[current_variable].append(node)
            case ('R',False):
                # input_variable_1 is voltage_variable
                function = input_variable_1/element_parameter
                get_destination_nodes_of_variable[voltage_variable].append(node)
            case ('D',True):
                # input_variable_1 is current_variable
                V_T = 26E-3
                model_name = get_model[name]
                IS = model_information[model_name]["IS"]
                nV_T = V_T*model_information[model_name]["N"]
                # sympy.log is the natural logarithm ln
                function = nV_T*sympy.log(input_variable_1/IS + 1)
                get_destination_nodes_of_variable[current_variable].append(node)
            case ('D',False):
                # input_variable_1 is voltage_variable
                V_T = 26E-3
                model_name = get_model[name]
                IS = model_information[model_name]["IS"]
                nV_T = V_T*model_information[model_name]["N"]
                # RS=5
                function = IS*(sympy.E**(input_variable_1/nV_T)-1)
                get_destination_nodes_of_variable[voltage_variable].append(node)
            case ('L',False):
                # input_variable_1 is voltage_variable
                function = sympy.Integral(input_variable_1/element_parameter,t)
                get_destination_nodes_of_variable[voltage_variable].append(node)
            case ('I',False):
                function = None
            case (_,True):
                raise Exception(f"Component {component} not expected on normal tree")
            case (_,False):
                raise Exception(f"Component {component} not expected on tree links")
        SFG.add_node(node,fun=function)

        if component in source_components:
            continue

        # Add nodes for compatibility equations (KVL)
        if not is_in_normal_tree:
            function = "sum"
            node = (element,"KVL")
            get_source_node_of_variable[voltage_variable] = node
            SFG.add_node(node,fun=function)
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
            for cycle_element_edge in cycle[0:-1]:
                cycle_element_name = multi_normal_tree.edges[cycle_element_edge]['name']
                if cycle_element_edge[0:2] == voltage_orientation_of_element[cycle_element_name]:
                # Add destinations for positive voltage variables
                    cycle_voltage_variable = sympy.symbols(f'V_{cycle_element_name}')
                    get_destination_nodes_of_variable[cycle_voltage_variable].append(node)
                else:
                # Add nodes and edges for negative voltage variables
                    cycle_variable_name = f'V_{cycle_element_name}'
                    add_minus_1_node(SFG,node,cycle_variable_name,input_variable_1,
                                     get_source_node_of_variable,get_destination_nodes_of_variable)
                    
        
        # Add nodes for continuity equations (KCL)
        else: # if is_in_normal_tree:
            function = "sum"
            node = (element,"KCL")
            get_source_node_of_variable[current_variable] = node
            SFG.add_node(node,fun=function)
            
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
                    continue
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
                negative_current_variable_name = f'I_{negative_current_element_name}'
                add_minus_1_node(SFG,node,negative_current_variable_name,input_variable_1,
                                    get_source_node_of_variable,get_destination_nodes_of_variable)

            normal_tree_for_KCL.add_edge(*cmg_edge[0:2])
        
    # Add edges
    for variable in get_source_node_of_variable.keys():
        source = get_source_node_of_variable[variable]
        for destination in get_destination_nodes_of_variable[variable]:
            SFG.add_edge(source,destination,variable=variable)

    return SFG