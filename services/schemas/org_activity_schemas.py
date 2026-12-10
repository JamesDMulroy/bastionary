import datetime

from pydantic import BaseModel, Field, validator, BaseModel as Base

class OrgActivityCreate(Base):
    class Config:
        orm = True

    class Args:
        org_id = None  # int32

        title = ''  # str
        title__en = Field(alias='title', required=False)

        description = ''  # str
        description__en = Field(alias='description', required=False)

        category = Field(alias='category', required=False)
        category_id = None  # int32

        start_time = None  # datetime
        start_time__date = Field(alias='start_time', required=False)

        end_time = None  # datetime
        end_time__date = Field(alias='end_time', required=False)

        location = Field(alias='location', required=False)

        created_at = None  # datetime
        created_at__date = Field(alias='created_at', required=False)

        updated_at = None  # datetime
        updated_at__date = Field(alias='updated_at', required=False)

        class Meta:
            example = {
                "title": "Activity 1",
                "description": "",
                "category": "category: category1",
                "start_time": "2023-01-01T14:00:00",
                "end_time": "2023-01-01T16:00:00",
                "location": "",
                "created_at": "2023-01-01T14:00:00",
                "updated_at": "2023-01-01T14:00:00"
            }
            allow_population_error_size = 0

    class Schema:
        class Model:
            org_id = OrgActivityCreateArgs.org_id
            title = OrgActivityCreateArgs.title
            title__en = OrgActivityCreateArgs.title__en
            description = OrgActivityCreateArgs.description
            description__en = OrgActivityCreateArgs.description__en
            category = OrgActivityCreateArgs.category
            category_id = OrgActivityCreateArgs.category_id
            start_time = OrgActivityCreateArgs.start_time
            start_time__date = OrgActivityCreateArgs.start_time__date
            end_time = OrgActivityCreateArgs.end_time
            end_time__date = OrgActivityCreateArgs.end_time__date
            location = OrgActivityCreateArgs.location
            created_at = OrgActivityCreateArgs.created_at
            created_at__date = OrgActivityCreateArgs.created_at__date
            updated_at = OrgActivityCreateArgs.updated_at
            updated_at__date = OrgActivityCreateArgs.updated_at__date

class OrgActivityUpdate(Base):
    class Config:
        orm = True

    class Args:
        org_id = None  # int32

        title = ''  # str
        title__en = Field(alias='title', required=False)

        description = ''  # str
        description__en = Field(alias='description', required=False)

        category = Field(alias='category', required=False)
        category_id = None  # int32

        start_time = None  # datetime
        start_time__date = Field(alias='start_time', required=False)

        end_time = None  # datetime
        end_time__date = Field(alias='end_time', required=False)

        location = Field(alias='location', required=False)

        created_at = None  # datetime
        updated_at = None  # datetime

        class Meta:
            example = {
                "title": "",
                "description": "",
                "category": "",
                "start_time": "2023-01-01T14:00:00",
                "end_time": "2023-01-01T14:00:00",
                "location": "",
                "created_at": "2023-01-01T14:00:00",
                "updated_at": "2023-01-01T14:00:00"
            }
            allow_population_error_size = 0

    class Schema:
        class Model:
            org_id = OrgActivityUpdateArgs.org_id
            title = OrgActivityUpdateArgs.title
            title__en = OrgActivityUpdateArgs.title__en
            description = OrgActivityUpdateArgs.description
            description__en = OrgActivityUpdateArgs.description__en
            category = OrgActivityUpdateArgs.category
            category_id = OrgActivityUpdateArgs.category_id
            start_time = OrgActivityUpdateArgs.start_time
            start_time__date = OrgActivityUpdateArgs.start_time__date
            end_time = OrgActivityUpdateArgs.end_time
            end_time__date = OrgActivityUpdateArgs.end_time__date
            location = OrgActivityUpdateArgs.location
            created_at = OrgActivityUpdateArgs.created_at
            updated_at = OrgActivityUpdateArgs.updated_at

class OrgActivityItem(Base):
    class Config:
        orm = True

    class Args:
        org_id = None  # int32

        title = ''  # str
        title__en = Field(alias='title', required=False)

        description = ''  # str
        description__en = Field(alias='description', required=False)

        category = Field(alias='category', required=False)
        category_id = None  # int32

        start_time = None  # datetime
        start_time__date = Field(alias='start_time', required=False)

        end_time = None  # datetime
        end_time__date = Field(alias='end_time', required=False)

        location = Field(alias='location', required=False)

        created_at = None  # datetime
        created_at__date = Field(alias='created_at', required=False)

        updated_at = None  # datetime
        updated_at__date = Field(alias='updated_at', required=False)

        class Meta:
            example = {
                "title": "Activity 1",
                "description": "",
                "category": "category: category1",
                "start_time": "2023-01-01T14:00:00",
                "end_time": "2023-01-01T16:00:00",
                "location": "",
                "created_at": "2023-01-01T14:00:00",
                "updated_at": "2023-01-01T14:00:00"
            }
            allow_population_error_size = 0

    class Schema:
        class Model:
            org_id = OrgActivityItemArgs.org_id
            title = OrgActivityItemArgs.title
            title__en = OrgActivityItemArgs.title__en
            description = OrgActivityItemArgs.description
            description__en = OrgActivityItemArgs.description__en
            category = OrgActivityItemArgs.category
            category_id = OrgActivityItemArgs.category_id
            start_time = OrgActivityItemArgs.start_time
            start_time__date = OrgActivityItemArgs.start_time__date
            end_time = OrgActivityItemArgs.end_time
            end_time__date = OrgActivityItemArgs.end_time__date
            location = OrgActivityItemArgs.location
            created_at = OrgActivityItemArgs.created_at
            created_at__date = OrgActivityItemArgs.created_at__date
            updated_at = OrgActivityItemArgs.updated_at
            updated_at__date = OrgActivityItemArgs.updated_at__date
