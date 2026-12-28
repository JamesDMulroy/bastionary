from models.organization import Organization, OrganizationDomain
from models.user import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from utils.errors import NotFoundError


async def create_org(name, slug, db: AsyncSession, parent_id=None, domain=None, owner_id=None):
    org = Organization(name=name, slug=slug, parent_id=parent_id, domain=domain, owner_id=owner_id)
    db.add(org)
    await db.commit()
    await db.refresh(org)
    return org

async def get_org(org_id, db: AsyncSession):
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalars().first()
    return org


async def require_org_owner(db: AsyncSession, org_id: str, user: User) -> Organization:
    org = await get_org(org_id, db)
    if not org:
        raise NotFoundError("Organization", str(org_id))
    if getattr(user, "is_superadmin", False) or org.owner_id == str(user.id):
        return org
    raise NotFoundError("Organization", str(org_id))

async def update_org(org_id, updates: dict, db: AsyncSession):
    org = await get_org(org_id, db)
    if not org:
        raise NotFoundError("Organization", str(org_id))
    for key, value in updates.items():
        setattr(org, key, value)
    await db.commit()
    await db.refresh(org)
    return org

async def delete_org(org_id, db: AsyncSession):
    org = await get_org(org_id, db)
    if not org:
        raise NotFoundError("Organization", str(org_id))
    await db.delete(org)
    await db.commit()
    return True

async def list_orgs(db: AsyncSession, parent_id=None, owner_id: str | None = None):
    query = select(Organization)
    if parent_id:
        query = query.where(Organization.parent_id == parent_id)
    if owner_id is not None:
        query = query.where(Organization.owner_id == owner_id)
    result = await db.execute(query)
    return result.scalars().all()

async def get_children(org_id, db: AsyncSession):
    result = await db.execute(select(Organization).where(Organization.parent_id == org_id))
    return result.scalars().all()

async def get_ancestors(org_id, db: AsyncSession):
    ancestors = []
    current_org = await get_org(org_id, db)
    for _ in range(5):
        if not current_org.parent_id:
            break
        current_org = await get_org(current_org.parent_id, db)
        if current_org:
            ancestors.append(current_org)
        else:
            break
    return ancestors

async def add_domain(org_id, domain, db: AsyncSession):
    org = await get_org(org_id, db)
    if not org:
        raise NotFoundError("Organization", str(org_id))
    org_domain = OrganizationDomain(org_id=org.id, domain=domain)
    db.add(org_domain)
    await db.commit()
    await db.refresh(org_domain)
    return org_domain

async def verify_domain(domain_id, db: AsyncSession):
    result = await db.execute(select(OrganizationDomain).where(OrganizationDomain.id == domain_id))
    org_domain = result.scalars().first()
    if not org_domain:
        raise NotFoundError("OrganizationDomain", str(domain_id))
    return org_domain

async def find_org_by_domain(email_domain, db: AsyncSession):
    result = await db.execute(select(Organization).join(OrganizationDomain).where(OrganizationDomain.domain == email_domain))
    org = result.scalars().first()
    return org

async def auto_assign_org(email, db: AsyncSession):
    domain = email.split('@')[-1]
    org = await find_org_by_domain(domain, db)
    return org
