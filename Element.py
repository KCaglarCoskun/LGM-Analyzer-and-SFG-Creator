import sympy

class Element:
    _s = sympy.symbols('s')

    def __init__(self,element_cct):
        name = element_cct.name
        self.voltage_variable = variable(f'V_{name}')
        self.current_variable = variable(f'I_{name}')
        try:
            element_param = element_cct.explicit_args[0]
        except IndexError:
            element_param = name
        try:
            self.element_parameter = float(element_param)
        except ValueError:
            self.element_parameter = sympy.symbols(element_param,positive=True)

    def get_function(self,is_in_normal_tree):
        if is_in_normal_tree:
            return self.function_in_normal_tree
        else: return self.function_in_tree_links

    def get_linear_gain(self,is_in_normal_tree):
        if is_in_normal_tree:
            return self.linear_gain_in_normal_tree
        else: return self.linear_gain_in_tree_links
    
    def get_variable(self,variable_type):
        if variable_type == 'Voltage':
            return self.voltage_variable
        elif variable_type == 'Current':
            return self.current_variable
        elif variable_type == 'Controlling':
            return self.controlling_variable
    
    def set_elemental_node(self,elemental_node):
        self.elemental_node = elemental_node
    
    def get_elemental_node(self):
        return self.elemental_node

class IndependentSourceElement(Element):
    def __init__(self,element_cct):
        super().__init__(element_cct)
        self.function_in_normal_tree = None
        self.function_in_tree_links = None

class VCVS(Element): # Voltage Controlled Voltage Source (E)
    def __init__(self,element_cct):
        super().__init__(element_cct)
        self.controlling_variable = sympy.symbols(f'V_{element_cct.name}_ctrl')
        self.function_in_normal_tree = 'sum'
        self.linear_gain_in_normal_tree = self.element_parameter

class VCCS(Element): # Voltage Controlled Current Source (G)
    def __init__(self,element_cct):
        super().__init__(element_cct)
        self.controlling_variable = sympy.symbols(f'V_{element_cct.name}_ctrl')
        self.function_in_tree_links = 'sum'
        self.linear_gain_in_tree_links = self.element_parameter

class Capacitor(Element):
    def __init__(self,element_cct):
        super().__init__(element_cct)
        t = sympy.symbols('t')
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = sympy.Integral(input_variable_1/self.element_parameter,t)
        self.function_in_tree_links = sympy.Derivative(input_variable_1*self.element_parameter,t)
        self.linear_gain_in_normal_tree = 1/(self.element_parameter*self._s)
        self.linear_gain_in_tree_links = self.element_parameter*self._s

class Inductor(Element):
    def __init__(self,element_cct):
        super().__init__(element_cct)
        t = sympy.symbols('t')
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = sympy.Derivative(input_variable_1*self.element_parameter,t)
        self.function_in_tree_links = sympy.Integral(input_variable_1/self.element_parameter,t)
        self.linear_gain_in_normal_tree = self.element_parameter*self._s
        self.linear_gain_in_tree_links = 1/(self.element_parameter*self._s)

class Resistor(Element):
    def __init__(self,element_cct):
        super().__init__(element_cct)
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = self.element_parameter*input_variable_1
        self.function_in_tree_links = input_variable_1/self.element_parameter
        self.linear_gain_in_normal_tree = self.element_parameter
        self.linear_gain_in_tree_links = 1/self.element_parameter

class Diode(Element):
    def __init__(self,element_cct,model_information):
        super().__init__(element_cct)
        V_T = 26E-3
        IS = model_information['IS']
        nV_T = V_T*model_information['N']
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = nV_T*sympy.log(input_variable_1/IS + 1)
        self.function_in_tree_links = IS*(sympy.E**(input_variable_1/nV_T)-1)

class Mosfet(Element):
    def __init__(self,element_cct,model_information):
        super().__init__(element_cct)
        self.voltage_variable = variable(f'V_{element_cct.name}_DS')
        self.current_variable = variable(f'I_{element_cct.name}_DS')
        # Setting W and L below is a hack. Try to fix this when version 1.5 of lcapy becomes public.
        w = sympy.S(50e-6)
        l = sympy.S(0.5e-6)
        kp = model_information['KP']
        mylambda = model_information['LAMBDA']
        Vth = model_information['VTO']
        input_variable_1 = sympy.symbols(f'x_1') # V_DS
        input_variable_2 = sympy.symbols(f'x_2') # V_GS
        self.function_in_normal_tree = None
        self.function_in_tree_links = (kp/2)*(w/l)*((input_variable_2 - Vth)**2)*(1 + mylambda * input_variable_1)

class variable(sympy.Symbol):
    # sympy.Symbol objects don't have an __init__ but a __new__. Therefore,
    # I don't need to call super().__init__(name). Also, the definition of 
    # __new__ forces me to add name to argument list even though I don't use it.
    def __init__(self,name):
        self.destiantion_nodes = set()
        self.minus_1_variable = None
    
    def get_destination_nodes(self):
        return self.destiantion_nodes
    
    def add_to_destination_nodes(self,node):
        self.destiantion_nodes.add(node)
    
    def set_minus_1_variable(self,minus_1_variable):
        self.minus_1_variable = minus_1_variable
    
    def get_minus_1_variable(self):
        return self.minus_1_variable

class node():
    def __init__(self,node_type):
        self.node_type = node_type
    def set_outgoing_variable(self,variable):
        self.outgoing_variable = variable
    def get_outgoing_variable(self):
        return self.outgoing_variable
    pass