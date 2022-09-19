import networkx as nx
import copy
from numpy import polynomial as P

def polynomial_approximation(expr,variable_ranges = None, polynomial_degree = 10):
    symbol, = expr.free_symbols
    if variable_ranges == None:
        domain = [-1,1]
    else:
        domain=variable_ranges[symbol.name]
    f = sympy.lambdify(symbol,expr)
    # f_i = P.Chebyshev.interpolate(f,10,domain=variable_ranges[symbol.name])
    order = polynomial_degree + 1
    xcheb = P.chebyshev.chebpts1(order) # Gets Chebyshev nodes in the interval [-1,1]
    x = P.polyutils.mapdomain(xcheb, [-1,1], domain) # Maps Chebyshev nodes to the input domain
    y = f(x) # Samples the function at the Chebyshev nodes
    f_L = P.Legendre.fit(x,y,polynomial_degree,domain=domain) # Fits a Legendre polynomial series to the sampled data.
    return f_L

def remove_node(SFG: nx.MultiDiGraph,node):
    ## (predecessor_node)---incoming_var--->(node)---outgoing_var--->(successor_node)
    # incoming_var = list(node.incoming_vars.keys())[0]
    outgoing_var = node.outgoing_variable
    successor_nodes = outgoing_var.destination_nodes
    predecessors_and_incoming_vars = [(predecessor,data_dict['variable'])
                        for predecessor, _, data_dict in SFG.in_edges(node,data=True)]
                        # if predecessor != node]
    for successor_node in successor_nodes:
        successor_node.function = successor_node.function.subs(outgoing_var,node.function)
        for predecessor_node, incoming_var in predecessors_and_incoming_vars:
            incoming_var.destination_nodes.add(successor_node)
            if not SFG.has_edge(predecessor_node,successor_node):
                SFG.add_edge(predecessor_node,successor_node,variable=incoming_var)
    for predecessor_node, incoming_var in predecessors_and_incoming_vars:
        incoming_var.destination_nodes.remove(node)
    SFG.remove_node(node)

def remove_reflexive(SFG,SFGs):
    for edge in list(SFG.edges(keys=True)):
        node1, node2, _ = edge
        if node1 == node2:
            solution_list = sympy.solve(node1.function - node1.outgoing_variable, node1.outgoing_variable)
            if len(solution_list) == 1:
                solution = solution_list[0]
            else:
                assert all([isinstance(solution,sympy.Piecewise) for solution in solution_list])
                # Merge solution list into one solution when they are both piecewise
                correct_arguments = list()
                for solution in solution_list:
                    correct_arguments.append([argument for argument in solution.args if argument[0] != sympy.nan][0])
                solution = sympy.Piecewise(*correct_arguments)
            node1.function = solution
            SFG.remove_edge(*edge)
            node1.outgoing_variable.destination_nodes.remove(node1)
            SFGs.append(copy.deepcopy(SFG))

def reduce_nonlinear_sfg(SFG,SFGs,variable_ranges = None, polynomial_degree = 10):
    io_nodes = [node for node in SFG.nodes() if node.function in {'input','output'}]
    n_nodes_not_to_remove = len(io_nodes) + 1
    n_nodes_to_remove = len(SFG.nodes()) - n_nodes_not_to_remove
    print(f'\rSimplification progress: 0/{n_nodes_to_remove}',end='')
    remove_reflexive(SFG,SFGs)
    while len(SFG.nodes()) > n_nodes_not_to_remove:
        in_degrees = dict(SFG.in_degree())
        out_degrees = dict(SFG.out_degree())
        node_to_edge_numbers = {node:in_degrees[node]*out_degrees[node]
                            for node in SFG.nodes()
                            if node not in io_nodes}
        min_new_edge_number = min(node_to_edge_numbers.values())
        for node in node_to_edge_numbers:
            if node_to_edge_numbers[node] == min_new_edge_number:
                remove_node(SFG,node)
                SFGs.append(copy.deepcopy(SFG))
                # if len(SFG.edges()) > len(set(SFG.edges())): # If multiple edges
                #     merge_parallel(SFG,SFGs)
                remove_reflexive(SFG,SFGs)
                break
        print(f'\rSimplification progress: {n_nodes_to_remove-len(SFG.nodes())+(n_nodes_not_to_remove)}/{n_nodes_to_remove}  ',end='')
    print('')
    # Transform final function to polynomial
    middle_node = [node for node in SFG.nodes() if node.function not in {'input','output'}]
    expr = middle_node[0].function
    expr_simple = expr.factor()
    num, den = sympy.fraction(expr_simple)
    # if ((den == 1) or isinstance(den,(sympy.Number,sympy.Integer,sympy.Float))) and isinstance(num,(sympy.Poly)):
    if ((den == 1) or isinstance(den,(sympy.Integer,sympy.Float))) and isinstance(num,(sympy.Poly)):
        middle_node[0].function = sympy.poly(num/den,middle_node[0].outgoing_variable)
    else:
        middle_node[0].function = polynomial_approximation(expr_simple,variable_ranges = variable_ranges, polynomial_degree = polynomial_degree)
    SFGs.append(copy.deepcopy(SFG))
    return SFGs

def remove_constant_node(SFGs,SFG,node):
    # (node) --> (child_node)
    value = node.function
    child_nodes = node.outgoing_variable.destination_nodes.copy()
    for child_node in child_nodes:
        if hasattr(child_node.function, 'free_symbols'): # If function is a sympy object
            child_node.function = child_node.function.subs(node.outgoing_variable,value)
            # if isinstance(child_node.function,sympy.Number):
            #     remove_constant_node(SFGs,SFG,child_node)
        else:
            raise Exception(f'Constant reduction could not be performed for the function: {child_node.function}')
    SFG.remove_node(node)
    SFGs.append(copy.deepcopy(SFG))
    for child_node in child_nodes:
        if hasattr(child_node.function,'is_constant'):
            if child_node.function.is_constant():
                remove_constant_node(SFGs,SFG,child_node)

import networkx as nx
import sympy

def reduce_constant_inputs(SFG, list_of_SFGs = None):
    if list_of_SFGs == None:
        list_of_SFGs = list()
    input_nodes = list()
    for node in SFG.nodes():
        if hasattr(node.function,'is_constant'):
            if node.function.is_constant():
                input_nodes.append(node)
    for node in input_nodes:
        remove_constant_node(list_of_SFGs,SFG,node)
        print(f'1 input removed. Its output was: {node.outgoing_variable}')
    print('')
    return list_of_SFGs