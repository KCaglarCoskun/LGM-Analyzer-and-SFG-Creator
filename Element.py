import sympy

class Element:
    _s = sympy.symbols('s')

    def __init__(self,element_cct,is_in_normal_tree):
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
        self.node = node('Elemental',element = self)

class SISOElement(Element):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)

        # Add nodes for elemental equations
        if is_in_normal_tree:
            self.node.outgoing_variable = self.voltage_variable
            self.secondary_variable = self.current_variable
        else:
            self.node.outgoing_variable = self.current_variable
            self.secondary_variable = self.voltage_variable
        self.secondary_variable.add_to_destination_nodes(self.node)

class SourceElement(Element):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)

        # Add nodes for elemental equations
        if is_in_normal_tree:
            self.node.outgoing_variable = self.voltage_variable
            self.secondary_variable = self.current_variable
        else:
            self.node.outgoing_variable = self.current_variable
            self.secondary_variable = self.voltage_variable

class IndependentSourceElement(SourceElement):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)
        if is_in_normal_tree:
            if element_cct.Voc.sympy['dc'].is_Number:
                self.function = element_cct.Voc.sympy['dc']
            else:
                self.function = 'input'
        else:
            if element_cct.Isc.sympy['dc'].is_Number:
                self.function = element_cct.Isc.sympy['dc']
            else:
                self.function = 'input'

class VCVS(SourceElement): # Voltage Controlled Voltage Source (E)
    def __init__(self,element_cct,is_in_normal_tree):
        assert is_in_normal_tree, "Voltage sources must be in the normal tree"
        super().__init__(element_cct,is_in_normal_tree)
        self.controlling_variable = sympy.symbols(f'V_{element_cct.name}_ctrl')
        # Only allowed on normal tree
        self.function = 'sum'
        self.linear_gain = self.element_parameter

class VCCS(SourceElement): # Voltage Controlled Current Source (G)
    def __init__(self,element_cct,is_in_normal_tree):
        assert not is_in_normal_tree, "Current sources are not allowed in the normal tree"
        super().__init__(element_cct,is_in_normal_tree)
        self.controlling_variable = sympy.symbols(f'V_{element_cct.name}_ctrl')
        # Only allowed on tree links
        self.function = 'sum'
        self.linear_gain = self.element_parameter

class Capacitor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)
        t = sympy.symbols('t')
        if is_in_normal_tree:
            self.function = sympy.Integral(self.secondary_variable/self.element_parameter,t)
            self.linear_gain = 1/(self.element_parameter*self._s)
        else:
            self.function = sympy.Derivative(self.secondary_variable*self.element_parameter,t)
            self.linear_gain = self.element_parameter*self._s

class Inductor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)
        t = sympy.symbols('t')
        if is_in_normal_tree:
            self.function = sympy.Derivative(self.secondary_variable*self.element_parameter,t)
            self.linear_gain = self.element_parameter*self._s
        else:
            self.function = sympy.Integral(self.secondary_variable/self.element_parameter,t)
            self.linear_gain = 1/(self.element_parameter*self._s)

class Resistor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree):
        super().__init__(element_cct,is_in_normal_tree)
        if is_in_normal_tree:
            self.function = self.element_parameter*self.secondary_variable
            self.linear_gain = self.element_parameter
        else:
            self.function = self.secondary_variable/self.element_parameter
            self.linear_gain = 1/self.element_parameter

class Diode(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree,model_information):
        super().__init__(element_cct,is_in_normal_tree)
        V_T = 26E-3
        IS = model_information['IS']
        nV_T = V_T*model_information['N']
        if is_in_normal_tree:
            self.function = nV_T*sympy.log(self.secondary_variable/IS + 1)
        else:
            self.function = IS*(sympy.E**(self.secondary_variable/nV_T)-1)

class Mosfet(Element):
    def __init__(self,element_cct,is_in_normal_tree,model_information):
        super().__init__(element_cct,is_in_normal_tree)
        self.voltage_variable = variable(f'V_{element_cct.name}_DS')
        self.current_variable = variable(f'I_{element_cct.name}_DS')
        self.gs_voltage_variable = variable(f'V_{element_cct.name}_GS')
        # Setting W and L below is a hack. Try to fix this when version 1.5 of lcapy becomes public.
        w = sympy.S(50e-6)
        l = sympy.S(0.5e-6)
        kp = model_information['KP']
        mylambda = model_information['LAMBDA']
        Vth = model_information['VTO']
        if is_in_normal_tree:
            raise NotImplementedError("Support for Mosfets on the normal tree are not yet implemented")
            # self.function = None
        else:
            self.function = (kp/2)*(w/l)*((self.gs_voltage_variable - Vth)**2)*(1 + mylambda * self.voltage_variable)
            self.node.outgoing_variable = self.current_variable
            self.voltage_variable.add_to_destination_nodes(self.node)

class variable(sympy.Symbol):
    # sympy.Symbol objects don't have an __init__ but a __new__. Therefore,
    # I don't need to call super().__init__(name). Also, the definition of 
    # __new__ forces me to add name to argument list even though I don't use it.
    def __init__(self,name):
        self.destination_nodes = set()
        self.minus_1_variable = None
    
    def add_to_destination_nodes(self,node):
        self.destination_nodes.add(node)

class node():
    def __init__(self,node_type,element = None):
        self.node_type = node_type
        if node_type == 'Elemental':
            assert element != None, "Elements should be set for Elemental nodes"
            self.element = element
        self.incoming_vars = set()
    def add_incoming_var(self,incoming_var):
        self.incoming_vars.add(incoming_var)