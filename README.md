# Braess's Paradox: interactive demo

A Streamlit app showing that adding a road can make everyone's trip slower.

- 6 drivers travel from node 1 to node 4.
- Roads 1-2 and 3-4 cost 10x, roads 2-4 and 1-3 cost 50+x, and the connector (either way) costs 10+x, where x = vehicles on the road.
- Without the connector: 3/3 split, everyone 83 min.
- With the connector: 2/2/2 split, everyone 92 min (+9 min).

## Run locally
    pip install -r requirements.txt
    python -m streamlit run app.py

## Files
- `app.py` - the Streamlit interface
- `network.py` - the traffic model (no UI)
- `requirements.txt` - dependencies for deployment
