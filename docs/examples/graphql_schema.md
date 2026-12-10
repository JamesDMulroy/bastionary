import graphql_schema

# Define a more complex GraphQL query
query = """
  query HeroQuery {
    hero {
      name
      appearance {
        height
        weight
      }
    }
    villains {
      name
      alterEgo {
        name
      }
    }
  }
"""

# Parse the query and print the parsed schema
schema = graphql_schema.Schema(query)
print(schema.types)  
# Output: 
# {
#   "HeroQuery": {
#     "hero": {
#       "name": "String",
#       "appearance": {
#         "height": "Int",
#         "weight": "Float"
#       }
#     },
#     "villains": {
#       "name": "String",
#       "alterEgo": {
#         "name": "String"
#       }
#     }
#   }
# }
