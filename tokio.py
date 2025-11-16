from gdb import *
import re

class ParsedTypeName:
    def __init__(self, tokens):
        self.tree = tokens

    def parse(s: str):
        """ Parse generic type name into a tree of nested arrays """

        tokens = []
        buf = ""
        stack = [tokens]

        i = 0
        while i < len(s):
            c = s[i]
            if c == '<':
                # start of generic list
                if buf.strip():
                    stack[-1].append(buf.strip())
                    buf = ""
                new_list = []
                stack[-1].append(new_list)
                stack.append(new_list)
            elif c == '>':
                if buf.strip():
                    stack[-1].append(buf.strip())
                    buf = ""
                stack.pop()
            elif c == ',':
                if buf.strip():
                    stack[-1].append(buf.strip())
                    buf = ""
            else:
                buf += c
            i += 1

        if buf.strip():
            stack[-1].append(buf.strip())

        return ParsedTypeName(tokens)

    def to_str(self) -> str:
        """ Flatten parsed type back into a string """

        if not self.tree:
            return ""

        out = ""
        for i,t in enumerate(self.tree):
            if isinstance(t, list):
                out += "<"
                out += ParsedTypeName(t).to_str()
                out += ">"
            else:
                out += ('' if i == 0 else ',') + t
        return out
    
    def to_str_pretty(self, indent=0, indent_step=2) -> str:
        """ Flatten parsed type back into a string with pretty formatting """

        if not self.tree:
            return ""
    
        cur_indent = " " * indent
    
        out = cur_indent
    
        for i, t in enumerate(self.tree):
            if isinstance(t, list):
                out += "<" + '\n' + ParsedTypeName(t).to_str_pretty(indent + indent_step, indent_step) + '\n'
                out += f"{cur_indent}>"
            else:
                out += f"{'' if i == 0 else ',\n' + cur_indent }{t}"
        return out

    def generics(self):
        """ Return top level generics of the type in a list, e.g. generics(A<B<C>, D>) =  [ B<C>, D ] """

        if not isinstance(self.tree, list):
            return []

        tokens = [ a for a in self.tree if isinstance(a, list) ][0]
        arg = []
        arguments = []

        for tok in tokens:
            if isinstance(tok, str):
                if arg:
                    arguments.append(ParsedTypeName(arg))
                arg = [tok]
            elif isinstance(tok, list):
                arg.append(tok)

        if arg:
            arguments.append(ParsedTypeName(arg))

        return arguments

class Term:
    """ Some fancy terminal printing helpers """

    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    BOLD = "\033[1m"
    RESET = "\033[0m"

    def print_error(m):
        print(f"{Term.RED}{m}{Term.RESET}")

    def print_task(task_id, shard, is_running, task, pretty = False):
        def ident(level):
            print('  ' * (level + 1), end = '')

        if is_running:
            status = f"{Term.GREEN}▶{Term.RESET}"
        else:
            status = f"{Term.YELLOW}■{Term.RESET}"

        print(f"{status} id = {task_id} shard = {shard}",)

        if pretty:
            print(ParsedTypeName.parse(task).to_str_pretty())
        else:
            print(task)

class Args:
    def __init__(self):
        self.command = 'list'
        self.pretty = False
        self.set_var = False
        self.add_history = False
        self.task_id = None

    def parse(args):
        this = Args()

        args = args.split()

        for arg in args:
            if arg == '-p' or arg == '--pretty':
                this.pretty = True
            elif arg == '-h':
                this.add_history = True
            elif arg == '-v':
                this.set_var = True
            elif arg in [ 'list', 'state', 'help' ]:
                this.command = arg
            elif this.command == 'state' and this.task_id is None:
                this.task_id = int(arg)
            else:
                raise ValueError("invalid arguments")

        if this.command == 'state' and this.task_id is None:
            raise ValueError("task id is not specified")

        return this

    def usage():
        print(
'''
tokio-tasks [-p | --pretty] [-v] [-h] [COMMAND]'

Commands:
    list            -- list tasks (default if command is not provided)
    state TASK_ID   -- print internal state of the given tasks's future
    help            -- print this message

Options:
    -p | --pretty   -- pretty print future type or state
    -h              -- add future state to GDB history (used with state command)
    -v              -- set convenience variable 'task_state' (used with state command)
''')

class TaskInfo:
    def __init__(self):
        self.shard = None
        self.future_type = None
        self.cell = None
        pass

    def task_id(self):
        task_id = self.cell[0]['core']['task_id']['__0']
        if not task_id.type.is_scalar:
            task_id = task_id['__0']['__0']
        return task_id

class TokioTasks (gdb.Command):
  """Display a list of all tokio tasks on the runtime of the selected thread"""

  def __init__ (self):
    super (TokioTasks, self).__init__ ("tokio-tasks", gdb.COMMAND_USER)

  def walk_tasks(self):
    # get runtime context of the current thread from the thread-local CONTEXT variable
    ctx = parse_and_eval("('tokio::runtime::context::Context')'tokio::runtime::context::CONTEXT::{{constant}}::{{closure}}::VAL'")

    try:
        handle = ctx['current']['handle']['value']['value']['Some']['__0']['MultiThread']['__0']['ptr']['pointer']['data']
    except:
        Term.print_error("No multithreaded Tokio runtime context found")
        return

    lists = handle['shared']['owned']['list']['lists']
    shards = int(lists['length'])

    for i in range(0, shards):
        try:
            next_task = lists['data_ptr'][i]['__1']['data']['value']['head']

            # go over task list
            while True:
                try:
                    header_ptr = next_task['Some']['__0']['pointer']
                except:
                    # empty shard
                    break

                # get the poll function symbol from the poll function address in the vtable
                poll = header_ptr[0]["vtable"]["poll"]
                poll_block = block_for_pc(int(poll))
                pollfn_name = poll_block.function.name if poll_block.function is not None else poll_block.superblock.function.name

                running_state = int(header_ptr[0]['state']['val']['inner']['value']['v']['value'])

                # parse future type name from the poll function
                # this is T in tokio::runtime::task::raw::poll<T, H>
                # we will also need H to construct Cell type a bit later
                pollfn_generics = ParsedTypeName.parse(pollfn_name).generics()
                sched_type_name = pollfn_generics[1].to_str()
                future_type_name = pollfn_generics[0].to_str()
                future_sym, _ = lookup_symbol(future_type_name)
                future_type = future_sym.type

                # construct cell type and cast Header to Cell
                cell_name = f"tokio::runtime::task::core::Cell<{future_type.name}, {sched_type_name}>"
                cell_typ = lookup_type(cell_name)
                cell = header_ptr.cast(cell_typ.pointer())

                info = TaskInfo()
                info.shard = i
                info.cell = cell;
                info.future_type = future_type

                yield info

                next_task = cell[0]['trailer']['owned']['inner']['value']['next']
        except Exception as e:
            print(i, e)
            pass


  def list_tasks(self, args):
      for task in self.walk_tasks():
          task_id = task.task_id()

          running_state = int(task.cell[0]['header']['state']['val']['inner']['value']['v']['value'])

          Term.print_task(task_id, task.shard, running_state & 1, task.future_type.name, pretty = args.pretty)

  def print_task_state(self, args):
      for task in self.walk_tasks():
          if task.task_id() != args.task_id:
              continue

          try:
              #state = task.cell[0]['core']['stage']['stage']['__0']['value']['Running']['__0']['inner']['value']
              state = task.cell[0]['core']['stage']['stage']['__0']['value']['Running']['__0']
              if any(map(lambda t: t.name == "inner", state.type.fields())):
                  state = state['inner']['value']
          except:
              print('cannot get state, probably finished')
              return

          print('state of type', state.type, 'at', state.address, ':')
          if args.set_var:
              set_convenience_variable("task_state", state)
          if args.add_history:
              add_history(state)

          if args.pretty:
              print(state.format_string(styling = True, pretty_arrays = True, pretty_structs = True, symbols = True))
          else:
              print(state.format_string())

  def invoke (self, arg, from_tty):
      try:
          args = Args.parse(arg)

          if args.command == 'help':
              Args.usage()
          elif args.command == 'list':
              self.list_tasks(args)
          elif args.command == 'state':
              self.print_task_state(args)

      except Exception as e:
          print('invalid arguments: ', e)
          Args.usage()

TokioTasks()
