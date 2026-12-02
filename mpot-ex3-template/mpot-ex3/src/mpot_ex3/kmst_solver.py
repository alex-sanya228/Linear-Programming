import argparse
import sys
from pathlib import Path

import gurobipy as gp
import networkx as nx

from mpot_ex3.model import create_model, lazy_constraint_callback
from mpot_ex3.util import read_instance

if __name__ == "__main__":
    # parse command line arguments
    parser = argparse.ArgumentParser(description="ILP-based k-MST solver")
    parser.add_argument("--instance", type=str, required=True, help="path to instance file")
    parser.add_argument("--k", type=int, required=True, help="instance parameter k")
    parser.add_argument("--formulation", required=True, choices=["cec", "dcc"])
    parser.add_argument("--threads", type=int, default=1, help="maximum number of threads to use")
    parser.add_argument("--timelimit", type=int, default=3600, help="time limit (in seconds)")
    parser.add_argument("--memorylimit", type=float, default=8, help="memory limit (in GB)")
    args = parser.parse_args()

    inst = Path(args.instance).stem
    model_name = f"{inst}_{args.k}_{args.formulation}"

    G: nx.Graph = read_instance(args.instance)
    # hint: use a directed graph in your formulations! add an artificial root node!

    # context handlers take care of disposing resources correctly
    with gp.Model(model_name) as model:
        model._original_graph = G
        model._k = args.k
        model._formulation = args.formulation

        create_model(model)
        model.update()

        if not model.IsMIP:
            sys.exit(f"Error: Your formulation for '{args.formulation}' is not a (mixed) integer linear program.")
        if model.IsQP or model.IsQCP:
            sys.exit(f"Error: Your formulation for '{args.formulation}' is non-linear.")

        # write model to file in readable format (useful for debugging)
        # model.write("model.lp")

        # set thread, time and memory limit
        if args.threads:
            model.Params.Threads = args.threads
        if args.timelimit:
            model.Params.TimeLimit = args.timelimit
        if args.memorylimit:
            model.Params.SoftMemLimit = args.memorylimit

        # tell Gurobi that the model is not complete for CEC and DCC formulations (needs to be considered in presolving)
        model.Params.LazyConstraints = 1

        # some parameters to control Gurobi's output and other aspects in the solution process
        # feel free to change them / add new ones as you see fit
        # (see https://docs.gurobi.com/projects/optimizer/en/current/concepts/parameters.html)
        # model.Params.OutputFlag = 0
        # model.Params.MIPFocus = 2

        # by default, Gurobi considers the incumbent solution to be optimal if the gap is <= 0.0001
        # this setting ensures that Gurobi doesn't stop prematurely in these cases
        model.Params.MIPGap = 0

        model.optimize(lazy_constraint_callback)
